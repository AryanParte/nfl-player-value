"""Retrospective measurement check. No EPA, reassignments, or player scores."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import socket

from nfl_value.defense_explorer import EVENT_COLUMNS, event_credits
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows as event_rows
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from scripts import qb_appearance_study as primary, qb_appearances as events

DESIGN = "2b2aaa6eca414e9c9ea9cd7a02554f9a777c0767b76e406ab7ac8609da35baf0"
ORIGINAL = "fd302b3f6a72754664ead696ad3e30f8142d0af8681b21bb9b4e68c31a33b266"


def match(rows, plays):
    """Restrict to the exact training games, retaining all ledger keys within them."""
    lineups = {(r["game_id"], r["play_id"]): r for r in rows}
    if not lineups or len(lineups) != len(rows):
        raise ValueError("empty or duplicate rich keys")
    games = {k[0] for k in lineups}
    matched = {}
    for p in plays:
        key = (p["game_id"], p["play_id"])
        if key[0] not in games:
            continue
        if key in matched or key not in lineups:
            raise ValueError("unexpected matched key")
        lineup = lineups[key]
        if any(p[k] != lineup[k] for k in ("offense_team", "defense_team")):
            raise ValueError("sides disagree")
        matched[key] = (p, lineup)
    if matched.keys() != lineups.keys():
        raise ValueError("incomplete matched games")
    return matched


def diagnose_qbs(matched, sides, previous):
    direct = events.clean_events([p for p, _ in matched.values()], sides)
    by_play = {}
    appearances = Counter()
    for key, (p, r) in matched.items():
        side = p["game_id"], p["offense_team"]
        ids = sides.get(side, set()).intersection(r["offense_players"])
        by_play[key] = ids
        appearances.update((player, *side) for player in ids)
    named = set()
    gaps = Counter()
    by_kind = defaultdict(Counter)
    by_number = defaultdict(Counter)
    for a in direct:
        key = (a.player, *a.side)
        named.add(key)
        roster = by_play[a.key]
        category = (
            "corroborated"
            if a.player in roster
            else (
                "wrong_side"
                if a.player in matched[a.key][1]["defense_players"]
                else "identity_disagreement"
            )
        )
        by_kind[matched[a.key][0]["event_kind"]][category] += 1
        by_number[str(len(roster)) if len(roster) < 2 else "multiple"][category] += 1
        if a.player not in roster:
            gaps[key] += 1
    totals = Counter()
    for d in by_kind.values():
        totals.update(d)
    shared = named & appearances.keys()
    extra = appearances.keys() - named
    agreement = dict(shared=len(shared), direct_only=len(named - shared), lineup_only=len(extra))
    if agreement != previous["player_games"] or dict(totals) != previous["exact_actor_checks"]:
        raise ValueError("QB comparisons differ from original")
    return dict(
        by_event=by_kind,
        by_cohort_qbs=by_number,
        games_with_disagreement=len({g for _, g, _ in gaps}),
        player_games_with_disagreement=len(gaps),
        largest_disagreement_count=max(gaps.values(), default=0),
        discrepancies_seen_elsewhere=sum(n for key, n in gaps.items() if key in shared),
        lineup_only_snap_counts=Counter(
            str(appearances[k]) if appearances[k] < 3 else "3+" for k in extra
        ),
    )


def diagnose_defense(matched, source):
    """Preserve event totals and identity checks separately, including two half sacks."""
    appeared = defaultdict(set)
    for (game, _), (p, row) in matched.items():
        appeared[game, p["defense_team"]].update(row["defense_players"])
    results = {"sacks": Counter(), "interceptions": Counter()}
    problems = Counter()
    visited = set()
    for row in source:
        key = row["game_id"], int(row["play_id"])
        if key not in matched:
            continue
        if key in visited:
            raise ValueError("duplicate defensive event key")
        visited.add(key)
        p, lineup = matched[key]
        credits, issues = event_credits(row, p["event_kind"])
        problems.update(issues)
        for metric, flag in (("sacks", "sack"), ("interceptions", "interception")):
            counts = results[metric]
            if row[flag] not in {"0", "1"}:
                counts["unknown_flag"] += 1
            if row[flag] != "1":
                continue
            counts["flagged"] += 1
            if not credits[metric]:
                counts["unresolved"] += 1
                continue
            if sum(credits[metric].values()) != 1:
                raise ValueError("invalid event credit")
            supported = 0.0
            for player, value in credits[metric].items():
                counts["identities"] += 1
                if player in lineup["defense_players"]:
                    counts["same_side"] += 1
                    supported += value
                else:
                    counts["wrong_side" if player in lineup["offense_players"] else "absent"] += 1
                    if player in appeared[key[0], p["defense_team"]]:
                        counts["discrepancies_seen_elsewhere"] += 1
            counts["supported_credit"] += supported
            counts["full" if supported == 1 else "partial" if supported else "none"] += 1
    if visited != matched.keys():
        raise ValueError("incomplete event coverage")
    for c in results.values():
        if (
            c["identities"] != c["same_side"] + c["wrong_side"] + c["absent"]
            or c["flagged"] != c["unresolved"] + c["full"] + c["partial"] + c["none"]
            or c["supported_credit"] != c["full"] + 0.5 * c["partial"]
        ):
            raise ValueError("defensive identity accounting failed")
    return dict(results, issues=problems)


def audit():
    if sha256(Path("docs/ACTOR_DISAGREEMENT_DESIGN.md").read_bytes()) != DESIGN:
        raise ValueError("historical design changed")
    report = primary.audit()
    if sha256(json_bytes(report)) != ORIGINAL:
        raise ValueError("primary report mismatch")
    raw = SnapshotStore("data/raw/source-snapshots")
    cutoff = aware_time(primary.CUTOFF)
    ledger, evidence, games, meta = load_evidence(
        raw,
        SnapshotStore("data/derived/offensive-inputs"),
        primary.OFFENSE,
        primary.WEEKLY,
        cutoff=cutoff,
    )
    roster = {(r["player_id"], r["game_id"], r["team"]): r for r in evidence["player_games"]}
    schedule = {(g.game_id, g.team_id): g for g in games}
    plays = ledger["plays"]
    _, _, backs, _ = primary.workload.index_plays(plays, roster, schedule)
    sides = events.qb_sides(roster, backs)
    store = SnapshotStore("data/derived/defense-inputs")
    record = json.loads(store.read(primary.LINEUPS, manifest=True))
    rich = json.loads(store.read(record["objects"]["rich"]))
    model = json.loads(
        SnapshotStore("data/derived/defensive-model").read(primary.SPLIT, manifest=True)
    )
    matched = match(primary.training_rows(rich["plays"], model), plays)
    source = event_rows(primary.raw_body(raw, meta["source_receipts"]["pbp"]), EVENT_COLUMNS)
    paired = report["historical_paired"]
    return dict(
        design=DESIGN,
        primary=ORIGINAL,
        code=sha256(Path(__file__).read_bytes()),
        qb=diagnose_qbs(matched, sides, paired),
        defense=diagnose_defense(matched, source),
        provenance={
            k: paired[k]
            for k in (
                "source_receipts",
                "attribution",
                "license",
                "license_url",
                "split_report",
                "report",
            )
        },
        scoring_changed=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(audit()).decode(), end="")
