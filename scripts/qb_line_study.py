"""Replay the frozen offensive-line measurement study offline. Aggregates only."""

from collections import Counter
import json
from pathlib import Path
import re
import socket

from nfl_value.defense_inputs import replay_defense_inputs
from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from nfl_value.weekly_rosters import WEEKLY_ROSTER_COLUMNS, normalize_weekly_rosters
from scripts import actor_disagreement, pregame_followup, pregame_pairs
from scripts import qb_appearance_study as historical
from scripts import qb_appearances, qb_credit_inputs as inputs
from scripts import qb_line as line, qb_line_rank as rank, qb_season_links, qb_workload

PLAN = "0cdd67e1a8b086fdf2a19d4de6a686b4a898a13b8fe754b183ac09abd3ce7e35"
RANK_PLAN = "7cfc74cb5bb42a9df5dd1784f97a25c9ef7a643f2e236614bd50010a7d3729e5"
PRIOR = "c9ca4ec7853ba27acdde59bf3e2b8318cc47f4a9b9cb52c939a32b81a2eb01a8"
HISTORICAL = "e93594899b3e775416aba905fed1dd22cafb8efaa15d10f4b397b9a14cfdc794"


def chart_receipt(store, ref, year):
    receipt = replay(store, ref)
    src = receipt["source"]
    if (src["kind"], src["season"]) != ("depth_charts", year):
        raise ValueError("unexpected chart receipt")
    return receipt


def select(store, receipt, sides):
    rows = _rows(store.read(receipt["objects"]["raw"]), {"pos_grp"})
    return line.select(rows, sides, aware_time(receipt["retrieval"]["data"]))


def season(store, refs):
    credit = json.loads(inputs.pinned("docs/audits/2027-01-01-qb-credit.json", PRIOR))
    cells, weights = inputs.recover(store)
    if sha256(json_bytes(dict(cells=cells, weights=weights))) != credit["structure"]["sha256"]:
        raise ValueError("benchmark or workload changed")
    saved = json.loads(inputs.pinned("docs/audits/2026-12-30-qb-season-links.json", inputs.SEASON))
    src = saved["sources"]
    schedule = replay(store, src["schedules"]["receipt"])["audit"]["games"]
    columns = pregame_followup.COLUMNS
    rows = _rows(store.read(src["pbp"]["raw"]), columns)
    sides, games = qb_season_links.confirm(
        schedule,
        [{k: r[k] for k in columns} for r in rows],
        aware_time(saved["game_cutoff"]),
        aware_time(src["schedules"]["retrieval"]["data"]),
        aware_time(src["pbp"]["retrieval"]["data"]),
    )
    weeks = {game: schedule[game]["week"] for game in games}
    roster = normalize_weekly_rosters(
        _rows(store.read(src["weekly_rosters"]["raw"]), WEEKLY_ROSTER_COLUMNS), season=2026
    )
    captures = {ref: chart_receipt(store, ref, 2026) for ref in refs}
    latest = src["depth_charts"]["receipt"]
    if len(captures) != 10 or latest not in captures:
        raise ValueError("chart inventory changed")
    reconstructed = select(store, captures[latest], sides)
    times = {ref: max(map(aware_time, r["retrieval"].values())) for ref, r in captures.items()}
    timely, inventory = {}, {}
    for ref, group in line.archives(sides, times).items():
        inventory[ref or "missing"] = len(group)
        if ref is None:
            for s in group:
                timely[s.team_id, s.game_id] = line.Chart(issues=("no_prior_receipt",))
        else:
            timely.update(select(store, captures[ref], group))

    def report(lines):
        checked, identity = line.corroborate(lines, weeks, roster)
        return dict(
            chart=line.variation(lines, weeks, cells),
            checked=line.variation(checked, weeks, cells),
            identity=identity,
            line_comparisons=rank.comparisons(checked, cells),
        )

    return dict(
        qb_component_shifts=rank.shifts(cells, weights),
        reconstructed=report(reconstructed),
        timely=report(timely),
        prior_capture=inventory,
        paired=Counter(line.change(timely[k].ids, c.ids) for k, c in reconstructed.items()),
        dropped_from_qb_scope=dict(non_qb=28, unresolved=1),
        source_audit_sha256=inputs.SEASON,
        workload_sha256=credit["structure"]["sha256"],
    )


def training(raw):
    ledger, evidence, games, meta = load_evidence(
        raw,
        SnapshotStore("data/derived/offensive-inputs"),
        historical.OFFENSE,
        historical.WEEKLY,
        cutoff=aware_time(historical.CUTOFF),
    )
    store = SnapshotStore("data/derived/defense-inputs")
    defense = replay_defense_inputs(raw, store, historical.LINEUPS)
    if (
        defense["cutoff"] != meta["game_cohort_cutoff"]
        or {k: defense["source_receipts"][k] for k in ("pbp", "schedules")}
        != meta["source_receipts"]
    ):
        raise ValueError("historical sources differ")
    rich = json.loads(store.read(defense["objects"]["rich"]))
    model = json.loads(
        SnapshotStore("data/derived/defensive-model").read(historical.SPLIT, manifest=True)
    )
    matched = actor_disagreement.match(
        historical.training_rows(rich["plays"], model), ledger["plays"]
    )
    joined = {(r["player_id"], r["game_id"], r["team"]): r for r in evidence["player_games"]}
    _, _, backs, _ = qb_workload.index_plays(
        ledger["plays"], joined, {(g.game_id, g.team_id): g for g in games}
    )
    named = qb_appearances.clean_events(
        [p for p, _ in matched.values()], qb_appearances.qb_sides(joined, backs)
    )
    confirmed = [a for a in named if a.player in matched[a.key][1]["offense_players"]]
    if (len(matched), len(named), len(confirmed)) != (15803, 9946, 9899):
        raise ValueError("historical cohort changed")
    ids = {game for game, _ in matched}
    chart = chart_receipt(raw, HISTORICAL, 2025)
    lines = select(raw, chart, [g for g in games if g.game_id in ids])
    snaps = {
        key: ((p["offense_team"], p["game_id"]), r["offense_players"])
        for key, (p, r) in matched.items()
    }
    if {k for k, _ in snaps.values()} != lines.keys():
        raise ValueError("training team-game mismatch")
    return dict(
        all_plays=line.agreement(lines, snaps.values()),
        named_qb_events=line.agreement(lines, (snaps[a.key] for a in named)),
        corroborated_qb_events=line.agreement(lines, (snaps[a.key] for a in confirmed)),
        chart_issues=Counter(issue for c in lines.values() for issue in c.issues),
        depth_charts=HISTORICAL,
        lineup_report=historical.LINEUPS,
        offensive_report=historical.OFFENSE,
        split=historical.SPLIT,
        weekly_roster=historical.WEEKLY,
        attribution=defense["attribution"],
        license=defense["derived_participation_license"],
        license_url=defense["license_url"],
    )


def training_receipt(table):
    """Keep the FTN comparison table local. Retain provenance and the replay digest."""
    return {
        **{
            k: table[k]
            for k in (
                "depth_charts",
                "lineup_report",
                "offensive_report",
                "split",
                "weekly_roster",
                "attribution",
                "license",
                "license_url",
            )
        },
        "table_sha256": sha256(json_bytes(table)),
    }


def audit():
    plan = inputs.pinned("docs/QB_LINE_DESIGN.md", PLAN)
    inputs.pinned("docs/QB_LINE_RANK_DESIGN.md", RANK_PLAN)
    refs = re.findall(r"^- ([0-9a-f]{64})$", plan.decode(), flags=re.MULTILINE)
    raw = SnapshotStore(pregame_pairs.LOCAL)
    return dict(
        design_sha256=PLAN,
        prior_sha256=PRIOR,
        rank_design_sha256=RANK_PLAN,
        code={
            p.name: sha256(p.read_bytes())
            for p in (Path(__file__), Path(line.__file__), Path(rank.__file__))
        },
        season=season(raw, refs),
        historical=training_receipt(training(raw)),
        exact_participation_validated=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(audit()).decode(), end="")
