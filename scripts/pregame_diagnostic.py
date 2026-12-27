"""Diagnose missing pregame weight on the frozen chart comparison, offline only."""

from collections import Counter, defaultdict
from math import fsum
from pathlib import Path
import socket

from nfl_value.benchmarks import validate_player_id
from nfl_value.first_unit import DEFAULT_MAX_AGE, LAYOUTS, select_first_units
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.source_audit import aware_time, integer
from scripts import chart_timing as charts
from scripts import pregame_evidence as evidence
from scripts import pregame_pairs as pairs
from scripts import pregame_study as study

DESIGN = "1d75eb781ac8bc0bc22ce60be9d14e4820882545c4380d864d123e5f87a95024"
HISTORY = "9526ad70569bc9e6e9903093ec13f479be2fd8f12cf855de24c575d87bf7d9d7"
PROSPECTIVE = "cf793729dda5ab0104e3ff4c4327853021ce8402ca2179df5a48b820380d3611"
LOCK = "558e5824d1a1eed33ff86dcf78cda090d2694ff0769dfbd3f6f5acbec9185a29"


def envelope(games, role, view, reference):
    """TV limits for aggregate player weights with unconstrained unknown membership."""
    summary = evidence.benchmark(games, role, view, reference)
    p, q = defaultdict(list), defaultdict(list)
    shifts = Counter()
    for (team, game), mass in charts.cell_weights(games).items():
        key = team, game, role
        first, second = view[key], reference[key]
        if second.issues:
            return None
        for member in second.members:
            q[member].append(mass / len(second.members))
        if first.issues:
            continue
        for member in first.members:
            p[member].append(mass / len(first.members))
        if set(first.members) != set(second.members):
            shifts["same_time" if first.time == second.time else "different_time"] += 1

    missing = summary["unresolved_mass"]
    weights = [(fsum(p[i]), fsum(q[i])) for i in p.keys() | q.keys()]
    evidence._equal(fsum(x for x, _ in weights) + missing, 1)
    evidence._equal(fsum(y for _, y in weights), 1)
    lower = fsum(max(0, x - y) for x, y in weights)
    upper = 1 - fsum(min(x, y) for x, y in weights)
    evidence._equal(lower, (fsum(abs(x - y) for x, y in weights) - missing) / 2)
    evidence._equal(upper, lower + missing)
    if upper > summary["weighted_cell_tv"][1] + 1e-12 or shifts.total() != summary["disagree"]:
        raise ValueError("discrepancy disagrees with original cell audit")
    return dict(aggregate_tv=[lower, min(1.0, lower + missing)], changes=dict(shifts))


def stale_age(kickoff, pair, stamp):
    """Decompose elapsed time, preserving the strict boundary for a stale chart."""
    gaps = kickoff - pair.available, pair.available - pair.observed, pair.observed - stamp
    if gaps[0].total_seconds() <= 0 or any(t.total_seconds() < 0 for t in gaps):
        raise ValueError("misordered evidence")
    if kickoff - stamp <= DEFAULT_MAX_AGE:
        raise ValueError("expected a stale chart")
    return dict(
        seconds_to_kickoff=gaps[0].total_seconds(),
        seconds_to_availability=gaps[1].total_seconds(),
        seconds_to_retrieval=gaps[2].total_seconds(),
        availability_alone_too_old=gaps[0] > DEFAULT_MAX_AGE,
    )


def identity_gaps(today):
    games = today.window(dates=study.DATES)
    raw = select_first_units(today.rows(), games, requested_roles=charts.ROLES)
    times = {(s["team_id"], s["game_id"]): aware_time(s["snapshot_at"]) for s in raw["selections"]}
    results = []
    for issue in raw["issues"]:
        if issue["reason"] != "unresolved_player_identity" or issue["role"] != "IDL":
            continue
        team, game = issue["team_id"], issue["game_id"]
        (starter,) = (
            r
            for r in today.rows()
            if r["team"] == team
            and aware_time(r["dt"]) == times[team, game]
            and integer(r["pos_slot"], "slot", 1) == issue["slot"]
            and LAYOUTS[integer(r["pos_grp_id"], "formation", 1)][issue["slot"]]
            == (r["pos_abb"], integer(r["pos_rank"], "rank", 1), "IDL")
        )
        failed = []
        for field, validate in (
            ("gsis_id", validate_player_id),
            ("espn_id", lambda x: integer(x, "ESPN ID", 1)),
        ):
            try:
                validate(starter[field])
            except ValueError:
                failed.append(field)
        if not failed:
            raise ValueError("identity failure does not reproduce")
        results.append(dict(**issue, position=starter["pos_abb"], failed=failed))
    return results


def diagnose(today, archives, local):
    study.pinned("docs/PREGAME_DIAGNOSTIC_DESIGN.md", DESIGN)
    locked = study.prospective(today, SnapshotStore(study.STORE), expected=LOCK)
    report = study.history(today, archives, local)
    if sha256(json_bytes(locked)) != PROSPECTIVE or sha256(json_bytes(report)) != HISTORY:
        raise ValueError("original reports do not reproduce")
    games = today.window(weeks=study.WEEKS)
    reference = charts.chart(games, today.rows(), observed=today.observed)
    views, results = {}, {}
    for label, sources in (("releases", archives), ("plus_local", [*archives, local])):
        view, selected = evidence.lock(games, sources)
        verified = charts.reconcile(reference, view)
        views[label] = verified
        by_name = {pair.label: pair for pair in sources}
        stale = []
        for g in games:
            side = g.team_id, g.game_id
            cells = [verified[*side, r] for r in charts.ROLES]
            if any("stale_snapshot" in c.issues for c in cells):
                if not all("stale_snapshot" in c.issues and c.time == cells[0].time for c in cells):
                    raise ValueError("inconsistent age across roles")
                pair = by_name[selected[side]]
                stale.append(
                    dict(
                        game=g.game_id,
                        team=g.team_id,
                        source=pair.label,
                        **stale_age(g.kickoff, pair, cells[0].time),
                    )
                )
        results[label] = dict(
            stale=stale, roles={r: envelope(games, r, verified, reference) for r in charts.ROLES}
        )
    changes = defaultdict(Counter)
    for key, before in views["releases"].items():
        after = views["plus_local"][key]
        if before.issues:
            status = "both_missing" if after.issues else "gained"
        elif after.issues:
            status = "lost"
        else:
            status = "changed" if before.members != after.members else "same"
        changes[key[2]][status] += 1
    return dict(
        design_sha256=DESIGN,
        script_sha256=sha256(Path(__file__).read_bytes()),
        history_sha256=HISTORY,
        prospective_sha256=PROSPECTIVE,
        results=results,
        transitions=dict(changes),
        idl_gaps=identity_gaps(today),
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    store = SnapshotStore(pairs.LOCAL)
    result = diagnose(
        pairs.source_pair(store, pairs.TODAY, "dec27"),
        list(pairs.retained()),
        pairs.source_pair(store, pairs.DEC5, "dec05"),
    )
    print(json_bytes(result).decode(), end="")
