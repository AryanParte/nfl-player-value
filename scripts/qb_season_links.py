"""Reconstruct season team links from frozen local receipts with networking disabled."""

from collections import Counter
from pathlib import Path
import socket

from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows, _team_games
from nfl_value.readiness import _schedule_inventory
from nfl_value.schedules import CLOCK_COMPLETION, reconcile_game_coverage
from nfl_value.source_audit import aware_time
from nfl_value.weekly_rosters import WEEKLY_ROSTER_COLUMNS
from scripts import chart_timing as charts
from scripts import pregame_evidence as evidence
from scripts import pregame_followup as follow
from scripts import pregame_pairs as pairs
from scripts import pregame_revisions as revisions
from scripts import pregame_study as study
from scripts import qb_season_evidence as links
from scripts import qb_season_graph as graph
from scripts import ten_game_support as ten

PLAN = "9889fd3202e21842fd22ce36e826289454124af079c624fc08379213f33674ba"
WEEKLY = "80aecc5ea929ab7c7e25fd89e87a2b5263fe6b031c6582bdb25da6617555b6c3"
OBSERVATION = "7dc0f4fd34ab086e8eafd54356b9767152914a95b010343ba58544e17a71a591"


def confirm(schedule, rows, cutoff, schedule_at, play_at):
    if not _schedule_inventory(schedule)["complete"]:
        raise ValueError("incomplete season schedule")
    coverage = reconcile_game_coverage(
        schedule,
        rows,
        cutoff=cutoff,
        observed_at=max(schedule_at, play_at),
        policy_version=CLOCK_COMPLETION,
    )
    games = coverage["matched_games"]
    expected = {
        k for k, s in schedule.items() if s["season_type"] == "REG" and 1 <= s["week"] <= 16
    }
    if (
        not coverage["coverage_complete"]
        or {g["game_id"] for g in games} != expected
        or {g["week"] for g in games} != set(range(1, 17))
        or any(aware_time(g["scheduled_kickoff"]) >= min(schedule_at, play_at) for g in games)
    ):
        raise ValueError("expected every due game in Weeks 1 through 16")
    sides = _team_games(coverage)
    if len({s.team_id for s in sides}) != 32:
        raise ValueError("missing team")
    return sides, expected


def weekly(store):
    r = replay(store, WEEKLY)
    retrieval = aware_time(r["retrieval"]["data"])
    if (
        r["source"]["season"] != 2026
        or r["source"]["kind"] != "weekly_rosters"
        or retrieval.date().isoformat() != "2026-12-30"
    ):
        raise ValueError("unexpected weekly roster receipt")
    meta = dict(
        receipt=WEEKLY,
        raw=r["objects"]["raw"],
        revision=r["code_revision"],
        retrieval=r["retrieval"],
        updated=r["asset"]["updated_at"],
    )
    return meta, retrieval


def run(store):
    study.pinned("docs/QB_SEASON_LINKS_DESIGN.md", PLAN)
    record = ten.replay(store, 29, OBSERVATION)
    cutoff = aware_time(record["cutoff"])
    sources = {k: record["sources"][k] for k in ("schedules", "pbp", "depth_charts")}

    def rows(kind, cols):
        return _rows(store.read(sources[kind]["raw"]), cols)

    def observed(kind):
        return aware_time(sources[kind]["retrieval"]["data"])

    schedule = replay(store, sources["schedules"]["receipt"])["audit"]["games"]
    plays = [{k: r[k] for k in follow.COLUMNS} for r in rows("pbp", follow.COLUMNS)]
    sides, game_ids = confirm(schedule, plays, cutoff, observed("schedules"), observed("pbp"))
    linked, events = revisions.index((r for r in plays if r["game_id"] in game_ids), sides)
    first = pairs.source_pair(store, pairs.TODAY, "dec27")
    original = first.window(dates=study.DATES)
    locked, _ = evidence.lock(original, [first])
    earlier = ten.reconstruct(store, record, original, locked)
    if not earlier["games"] <= game_ids or earlier["links"] != {
        k: v for k, v in linked.items() if k[0] in earlier["games"]
    }:
        raise ValueError("ten-game play links differ")

    sources["weekly_rosters"], roster_at = weekly(store)
    if roster_at <= cutoff:
        raise ValueError("expected separate later roster evidence")
    roles = links.roster(
        rows("weekly_rosters", WEEKLY_ROSTER_COLUMNS), sides, {s.team_id for s in sides}, roster_at
    )
    chart = charts.chart(
        sides, rows("depth_charts", {"pos_grp"}), observed=observed("depth_charts")
    )
    result = links.compare(sides, events, roles, chart)
    if result["flagged"] != len(linked):
        raise ValueError("dropback keys did not reconcile")
    return dict(
        kind="qb-season-links-v1",
        season=2026,
        through_week=16,
        game_cutoff=record["cutoff"],
        retrospective=True,
        design_sha256=PLAN,
        observation_sha256=OBSERVATION,
        code={
            p.name: sha256(p.read_bytes())
            for p in map(
                Path, (__file__, links.__file__, graph.__file__, revisions.__file__, ten.__file__)
            )
        },
        sources=sources,
        completed_games=len(game_ids),
        team_games=len(sides),
        games_by_week=dict(Counter(str(schedule[g]["week"]) for g in game_ids)),
        games_sha256=sha256(json_bytes(sorted(game_ids))),
        reconciled_links=len(earlier["links"]),
        completion_policy=CLOCK_COMPLETION,
        results=result,
        qualification_granted=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run(SnapshotStore(pairs.LOCAL))).decode(), end="")
