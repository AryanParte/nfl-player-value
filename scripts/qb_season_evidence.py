"""Separate literal QB rosters, dropbacks and reconstructed first-unit mass."""

from collections import Counter, defaultdict
from fractions import Fraction

from nfl_value.roster_inputs import join_roster_evidence
from nfl_value.weekly_rosters import MISSING
from scripts import qb_season_graph as graph


def roster(rows, sides, teams, observed):
    joined, _ = join_roster_evidence(
        rows,
        season=2026,
        team_games=sides,
        season_teams=sorted(teams),
        workloads=[],
        retrieved_at=observed,
    )
    max_week = max(int(s.game_id.split("_")[1]) for s in sides)
    observations = joined["roster_observations"]
    by_week = defaultdict(list)
    secondary = defaultdict(set)
    inverse = defaultdict(set)
    for r in observations:
        player = r["player_id"]
        if r["game_type"] != "REG" or r["week"] > max_week:
            continue
        if player:
            by_week[player, r["week"]].append(r)
        espn = r["espn_id"]
        if espn not in MISSING:
            inverse[espn].add(r["source_gsis_id"])
            if player:
                secondary[player].add(espn)
    aliases = {
        p for p, ids in secondary.items() if len(ids) > 1 or any(len(inverse[i]) > 1 for i in ids)
    }
    listed = defaultdict(set)
    for (p, _), records in by_week.items():
        if len(records) == 1 and p not in aliases:
            r = records[0]
            if not r["issues"] and r["source_position_role"] == "QB":
                listed[p].add(r["team"])
    roles = {}
    for r in joined["player_games"]:
        p = r["player_id"]
        if p in aliases or r["issues"]:
            continue
        roles[p, r["team"], r["game_id"]] = r["source_position_role"]
    return dict(
        roles=roles,
        listed=dict(listed),
        secondary=secondary,
        aliases=aliases,
        ambiguous_player_weeks=sum(len(v) > 1 for v in by_week.values()),
    )


def actors(groups, roles):
    counts = Counter()
    status = defaultdict(set)
    for (t, g), opportunities in groups.items():
        for p, n in opportunities.items():
            if p is None:
                continue
            counts[p, t, g] += n
            status[p].add(roles.get((p, t, g)))
    labels = {}
    for p, values in status.items():
        if None in values:
            labels[p] = "unresolved_role"
        elif values == {"QB"}:
            labels[p] = "qb"
        elif "QB" in values:
            labels[p] = "mixed_role"
        else:
            labels[p] = "non_qb"
    by_events = Counter()
    eligible = {}
    for key, n in counts.items():
        label = labels[key[0]]
        by_events[label] += n
        if label == "qb":
            eligible[key] = n
    return counts, eligible, dict(actors=dict(Counter(labels.values())), events=dict(by_events))


def chart_support(sides, view, identity, excluded):
    cells = Counter()
    problems = Counter()
    listed = Counter()
    team_games = Counter(s.team_id for s in sides)
    for s in sides:
        t, g = s.team_id, s.game_id
        cell = view[t, g, "QB"]
        if cell.issues:
            cells["chart_issue"] += 1
            problems.update(cell.issues)
            continue
        ((p, espn),) = cell.members
        ids = identity["secondary"].get(p, set())
        if p in excluded or identity["roles"].get((p, t, g)) != "QB":
            cells["uncorroborated_qb"] += 1
        elif ids and espn not in ids:
            cells["secondary_mismatch"] += 1
        else:
            cells["supported"] += 1
            listed[p] += Fraction(1, len(team_games) * team_games[t])
    if cells.total() != len(sides):
        raise ValueError("lost a chart cell")
    return listed, dict(
        cells=dict(cells),
        chart_reasons=dict(problems),
        listed_qbs=len(listed),
        supported_mass=str(sum(listed.values())),
    )


def compare(sides, events, identity, view):
    teams = {s.team_id for s in sides}
    games = {s.game_id for s in sides}
    groups, unknown, conflicts = events
    all_counts, qb_counts, disposition = actors(groups, identity["roles"])
    named = graph.links_from_counts(all_counts)
    qb = graph.links_from_counts(qb_counts)
    roster_links = identity["listed"]
    if any(not ts <= roster_links.get(p, set()) for p, ts in qb.items()):
        raise ValueError("corroborated workload missing its weekly team")
    roster_movers = Counter()
    for p, ts in roster_links.items():
        if len(ts) > 1:
            n = len(ts & qb.get(p, set()))
            roster_movers[("zero", "one", "multiple")[min(n, 2)]] += 1
    unresolved = sum(row[None] for row in groups.values())
    flagged = sum(row.total() for row in groups.values())
    if unresolved + all_counts.total() != flagged or conflicts > unresolved:
        raise ValueError("unbalanced event counts")
    listing, charts = chart_support(sides, view, identity, named.keys() - qb.keys())
    primary = graph.describe(teams, qb)
    optimistic = graph.describe(teams, named)
    if primary["team_rank"] > optimistic["team_rank"]:
        raise ValueError("more evidence reduced rank")
    floor = max(1, optimistic["components"] - unresolved - unknown.total())
    return dict(
        flagged=flagged,
        unknown_flags=unknown.total(),
        unresolved_links=unresolved,
        conflicting_events=conflicts,
        named=disposition,
        ambiguous_player_weeks=identity["ambiguous_player_weeks"],
        primary=primary,
        all_named=optimistic,
        roster_only=graph.describe(teams, roster_links),
        roster_movers_by_supported_teams=dict(roster_movers),
        minimum_components_with_unknowns=floor,
        stress=graph.stress(teams, games, qb_counts),
        chart=charts,
        contrasts=graph.contrasts(teams, qb_counts, listing),
    )
