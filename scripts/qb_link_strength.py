"""Trace the support for team contrasts without using play outcomes."""

from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import socket

from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.offensive_inputs import EXCLUSION_FLAGS, _actors
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.source_audit import aware_time, integer
from nfl_value.weekly_rosters import WEEKLY_ROSTER_COLUMNS
from scripts import qb_season_graph as graph
from scripts import pregame_followup, pregame_pairs, pregame_revisions, pregame_study
from scripts import qb_season_evidence as links
from scripts import qb_season_links as season

PLAN = "90ca3afdb056fb21c2e54f6690a6b01e79f21ed43f4da8ed171d4eb7964e17fd"
REPORT = "8bca8e84b78c9a1eef1415340aba0fcc08ea92e4e9867b512e0747d901a085f2"


def paths(teams, links):
    """The study's tree formula does not apply to redundant or multi-way links."""
    adjacency = defaultdict(list)
    groups = graph.describe(teams, links)
    if groups["team_rank"] != groups["multi_team"] or any(len(ts) > 2 for ts in links.values()):
        raise ValueError("expected a forest of two-team links")
    for p, ts in links.items():
        if len(ts) == 2:
            a, b = sorted(ts)
            adjacency[a].append((b, p))
            adjacency[b].append((a, p))
    result = {}
    for start in sorted(teams):
        stack = [(start, [])]
        visited = {start}
        while stack:
            t, path = stack.pop()
            for u, p in adjacency[t]:
                if u in visited:
                    continue
                visited.add(u)
                legs = path + [(p, t, 1), (p, u, -1)]
                if start < u:
                    result[start, u] = legs
                stack.append((u, legs))
    if len(result) != groups["supported_team_pairs"]:
        raise ValueError("missing path")
    return result


def exposure(pair, legs, by_leg):
    """Linear weights on plays. A game can contain more than one contributing leg."""
    player = Counter()
    team = Counter()
    squared = Counter()
    critical = set()
    volumes = []
    for p, t, sign in legs:
        games = by_leg[p, t]
        n = games.total()
        volumes.append(n)
        if len(games) == 1:
            critical.update(games)
        w = Fraction(sign, n)
        for g, count in games.items():
            player[p] += count * w
            team[t] += count * w
            squared[g] += count * w * w
    a, b = pair
    total = squared.total()
    if (
        any(player.values())
        or team != Counter({a: 1, b: -1})
        or total != sum(Fraction(1, n) for n in volumes)
    ):
        raise ValueError("contrast weights do not reconcile")
    return dict(
        edges=len(legs) // 2,
        min_leg=min(volumes),
        squared_sum=str(total),
        max_game_fraction=str(max(squared.values()) / total),
        critical_games=len(critical),
    ), critical


def analyze(teams, games, counts):
    forest = paths(teams, graph.links_from_counts(counts))
    by_leg = defaultdict(Counter)
    for (p, t, g), n in counts.items():
        if g not in games:
            raise ValueError("unexpected game")
        by_leg[p, t][g] = n
    removed = defaultdict(set)
    for g in games:
        other = {key: v for key, v in counts.items() if key[2] != g}
        parts = graph.partition(teams, graph.links_from_counts(other))
        for a, b in forest:
            if parts[a] != parts[b]:
                removed[a, b].add(g)
    reports = []
    for pair, legs in forest.items():
        result, critical = exposure(pair, legs, by_leg)
        if critical != removed[pair]:
            raise ValueError("game deletion mismatch")
        reports.append(result)
    return dict(
        pairs=sorted(
            reports,
            key=lambda r: (
                r["edges"],
                r["min_leg"],
                r["squared_sum"],
                r["max_game_fraction"],
                r["critical_games"],
            ),
        ),
        fragile=sum(bool(r["critical_games"]) for r in reports),
        distinct_critical_games=len(set().union(*removed.values())),
    )


def aggregate(plays, linked, roles):
    """Build actor histories directly from keyed plays before applying the weekly test."""
    causes = Counter()
    counts = Counter()
    excluded = set()
    for row in plays:
        g = row["game_id"]
        key = g, integer(row["play_id"], "play_id")
        if key not in linked:
            continue
        team, p = linked[key]
        _, actors, issues = _actors(row)
        if not p:
            if any(row[f] != "0" for f in EXCLUSION_FLAGS):
                issues.append("unknown_exclusion_flag")
            causes["+".join(sorted(issues)) or "conflicting_teams"] += 1
            continue
        if actors["dropback"] != p or issues or team != row["posteam"]:
            raise ValueError("actor mismatch")
        if roles.get((p, team, g)) != "QB":
            excluded.add(p)
        counts[p, team, g] += 1
    if counts.total() + causes.total() != len(linked):
        raise ValueError("play inventory mismatch")
    return {k: v for k, v in counts.items() if k[0] not in excluded}, dict(causes)


def run(store):
    pregame_study.pinned("docs/QB_LINK_STRENGTH_DESIGN.md", PLAN)
    saved = json.loads(pregame_study.pinned("docs/audits/2026-12-30-qb-season-links.json", REPORT))
    if sha256(json_bytes(season.run(store))) != REPORT:
        raise ValueError("season replay differs")
    src = saved["sources"]

    def observed(kind):
        return aware_time(src[kind]["retrieval"]["data"])

    schedule = replay(store, src["schedules"]["receipt"])["audit"]["games"]
    fields = pregame_followup.COLUMNS
    plays = [{k: r[k] for k in fields} for r in _rows(store.read(src["pbp"]["raw"]), fields)]
    sides, games = season.confirm(
        schedule, plays, aware_time(saved["game_cutoff"]), observed("schedules"), observed("pbp")
    )
    teams = {s.team_id for s in sides}
    plays = [r for r in plays if r["game_id"] in games]
    linked, events = pregame_revisions.index(plays, sides)
    rows = _rows(store.read(src["weekly_rosters"]["raw"]), WEEKLY_ROSTER_COLUMNS)
    roles = links.roster(rows, sides, teams, observed("weekly_rosters"))["roles"]
    counts, issues = aggregate(plays, linked, roles)
    _, expected, _ = links.actors(events[0], roles)
    baseline = saved["results"]
    if (
        counts != expected
        or graph.describe(teams, graph.links_from_counts(counts)) != baseline["primary"]
        or sum(issues.values()) != baseline["unresolved_links"]
    ):
        raise ValueError("season counts differ")
    result = analyze(teams, games, counts)
    if result["distinct_critical_games"] != baseline["stress"]["remove_game"]["rank_losses"]:
        raise ValueError("season fragility differs")
    return dict(
        kind="qb-link-strength-v1",
        study_sha256=REPORT,
        design_sha256=PLAN,
        code_sha256=sha256(Path(__file__).read_bytes()),
        unresolved=issues,
        results=result,
        ranking_ready=False,
        qualification_granted=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run(SnapshotStore(pregame_pairs.LOCAL))).decode(), end="")
