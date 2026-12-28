"""Reconcile the fixed December 27 cohort with a separate observation, offline."""

import argparse
from pathlib import Path
import socket

from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.readiness import _schedule_inventory
from nfl_value.schedules import CLOCK_COMPLETION, CLOCK_COLUMNS, reconcile_game_coverage
from nfl_value.source_audit import aware_time
from scripts import chart_timing as charts
from scripts import pregame_evidence as evidence
from scripts import pregame_pairs as pairs
from scripts import pregame_study as study
from scripts import dropback_support as support
from scripts import pregame_identity as identity
from scripts.pregame_diagnostic import LOCK, PROSPECTIVE

DESIGN = "33f139eff07123464846c1ffba0975139b5d6adc4a3ec533b456974f0a2ba6ea"
AUDIT = "87a4a3b4287d1e0a95408b1d2727e2f227d0b7993cf37661964c852064d33eb8"
COLUMNS = (
    support.FIELDS
    | CLOCK_COLUMNS
    | {"play_type_nfl", "home_team", "away_team", "total_home_score", "total_away_score"}
)


def cohort(original, schedule, plays, cutoff, schedule_at, pbp_at):
    """Pin both sides and times. Only reconcile rows for unchanged fixtures."""
    if max(schedule_at, pbp_at) > cutoff:
        raise ValueError("observation after cutoff")
    extra = sorted(
        gid
        for gid, g in schedule.items()
        if g["season_type"] == "REG" and g["gameday"] in study.DATES and gid not in original
    )
    status = {}
    stable = {}
    for gid, old in original.items():
        g = schedule.get(gid)
        if not g:
            status[gid] = "missing_game"
        elif (
            g["season_type"] != "REG"
            or g["week"] != old["week"]
            or g["gameday"] != old["gameday"]
            or (g["away_team"], g["home_team"]) != old["teams"]
            or not g["scheduled_kickoff"]
            or aware_time(g["scheduled_kickoff"]) != old["kickoff"]
        ):
            status[gid] = "schedule_changed"
        else:
            stable[gid] = g
    if stable:
        coverage = reconcile_game_coverage(
            stable,
            (r for r in plays if r["game_id"] in stable),
            cutoff=cutoff,
            observed_at=cutoff,
            policy_version=CLOCK_COMPLETION,
        )
        for g in coverage["matched_games"]:
            gid = g["game_id"]
            status[gid] = (
                "confirmed" if original[gid]["kickoff"] < min(schedule_at, pbp_at) else "early_feed"
            )
        status.update({g["game_id"]: g["reason"] for g in coverage["unresolved_games"]})
        status.update(dict.fromkeys(coverage["not_due_game_ids"], "not_due"))
    if not status or status.keys() != original.keys():
        raise ValueError("incomplete dispositions")
    return dict(
        games=status,
        extra_games=extra,
        complete=not extra and set(status.values()) == {"confirmed"},
    )


def compare(sides, locked, completion, plays, depth, depth_at):
    confirmed = {k for k, v in completion["games"].items() if v == "confirmed"}
    ready = [s for s in sides if s.game_id in confirmed]
    comparable = [s for s in ready if s.kickoff < depth_at]
    later = charts.chart(comparable, depth, observed=depth_at) if comparable else {}
    for s in sides:
        for role in charts.ROLES:
            key = s.team_id, s.game_id, role
            if key not in later:
                issue = "early_chart_capture" if s.game_id in confirmed else "unconfirmed_game"
                later[key] = charts.Cell(None, (), (issue,))
    left = charts.reconcile(later, locked)
    right = charts.reconcile(locked, later)
    roles = {}
    for role in charts.ROLES:
        summary = evidence.benchmark(sides, role, left, right)
        roles[role] = dict(
            same=summary["agree"],
            changed=summary["disagree"],
            unresolved=summary["unresolved"],
            issues=summary["issues"],
            complete=completion["complete"] and summary["complete"],
        )
    direct = support.events((r for r in plays if r["game_id"] in confirmed), ready)
    original = {k: v for k, v in left.items() if k[1] in confirmed}
    return dict(
        confirmed_games=len(confirmed),
        scheduled_sides=len(sides),
        roles=roles,
        qb=support.compare(sides, original, right, direct),
    )


def analyze(store, ids):
    study.pinned("docs/PREGAME_FOLLOWUP_DESIGN.md", DESIGN)
    study.pinned("docs/audits/2026-12-27-pregame.json", AUDIT)
    first = pairs.source_pair(store, pairs.TODAY, "dec27")
    record = study.prospective(first, SnapshotStore(study.STORE), expected=LOCK)
    if sha256(json_bytes(record)) != PROSPECTIVE:
        raise ValueError("original pregame report changed")
    sides = first.window(dates=study.DATES)
    original = {s.game_id: first.schedule[s.game_id] for s in sides}
    if len(original) != 10 or len(sides) != 20 or len({s.team_id for s in sides}) != 20:
        raise ValueError("unexpected fixed cohort")
    locked, _ = evidence.lock(sides, [first])

    if (
        not {"schedules", "depth_charts", "pbp"}
        <= ids.keys()
        <= {"schedules", "depth_charts", "pbp", "rosters"}
    ):
        raise ValueError("unexpected or missing sources")
    meta, observations = {}, {}
    for kind, key in ids.items():
        r = replay(store, key)
        if r["source"]["kind"] != kind or r["source"]["season"] != 2026:
            raise ValueError("source kind or season mismatch")
        observations[kind] = aware_time(r["retrieval"]["data"])
        if observations[kind] <= first.available:
            raise ValueError("expected a later observation")
        meta[kind] = dict(
            receipt=key,
            retrieval=r["retrieval"],
            raw=r["objects"]["raw"],
            revision=r["code_revision"],
            updated=r["asset"]["updated_at"],
        )
        if kind == "schedules":
            schedule = r["audit"]["games"]
            if not _schedule_inventory(schedule)["complete"]:
                raise ValueError("incomplete schedule")
    cutoff = max(aware_time(t) for m in meta.values() for t in m["retrieval"].values())
    plays = [
        {k: row[k] for k in COLUMNS}
        for row in _rows(store.read(meta["pbp"]["raw"]), COLUMNS)
        if row["game_id"] in original
    ]
    completion = cohort(
        original, schedule, plays, cutoff, observations["schedules"], observations["pbp"]
    )
    depth = _rows(store.read(meta["depth_charts"]["raw"]), {"pos_grp"})
    results = compare(sides, locked, completion, plays, depth, observations["depth_charts"])
    roster = (
        _rows(store.read(meta["rosters"]["raw"]), {"espn_id", "position", "team", "gsis_id"})
        if "rosters" in meta
        else None
    )
    return dict(
        kind="pregame-followup-v1",
        design_sha256=DESIGN,
        lock_sha256=LOCK,
        completion_policy=CLOCK_COMPLETION,
        cutoff=cutoff.isoformat(),
        sources=meta,
        code={
            p.name: sha256(p.read_bytes())
            for p in map(Path, (__file__, support.__file__, identity.__file__))
        },
        completion=completion,
        results=results,
        pit=identity.diagnose(first, sides, roster),
        qualification_granted=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    parser = argparse.ArgumentParser(description=__doc__)
    for kind in ("schedules", "pbp", "depth_charts", "rosters"):
        parser.add_argument("--" + kind.replace("_", "-"), required=kind != "rosters")
    keys = {k: v for k, v in vars(parser.parse_args()).items() if v is not None}
    print(json_bytes(analyze(SnapshotStore(pairs.LOCAL), keys)).decode(), end="")
