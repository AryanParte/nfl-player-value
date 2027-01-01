"""Reconstruct the pinned prediction windows offline without scoring the sealed week."""

import json
from pathlib import Path
import socket

from nfl_value import offensive_inputs
from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.qb_recovery import prepare
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.roster_inputs import join_roster_evidence
from nfl_value.source_audit import aware_time
from nfl_value.weekly_rosters import WEEKLY_ROSTER_COLUMNS
from scripts import pregame_followup, pregame_pairs, qb_mover_cohort as cohort
from scripts import qb_season_links as season
from scripts.qb_allocation_study import pinned

PLAN = "6a8fff0ca6a83f62d38239fa8e0d3964838da3ef40f8db872b0cd8dc78eef784"
ARCHIVE = "ef66dd2f84fb358db6ec33c754b69900535042b0b6c52d1183f3b38916933a8c"
RECENT = "8bca8e84b78c9a1eef1415340aba0fcc08ea92e4e9867b512e0747d901a085f2"


def window(ledger, roster, sides, year, *, training):
    low, high = (1, 18) if training else (11, 16)
    rows, audit = prepare(ledger, roster, season=year, low_week=low, high_week=high)
    expected = {
        (s.team_id, s.game_id) for s in sides if low <= int(s.game_id.split("_")[1]) <= high
    }
    if (
        expected != {(r["offense_team"], r["game_id"]) for r in rows}
        or (training and len(expected) != 544)
        or {r["week"] for r in rows} != set(range(low, high + 1))
    ):
        raise ValueError("missing team-games in prediction window")
    return rows, audit


def test_ledger(rows, games):
    """Filter by the confirmed schedule before passing EPA to the existing play builder."""
    selected = [g for g in games if g["season_type"] == "REG" and 11 <= g["week"] <= 16]
    if not selected or any(not g["game_id"].startswith(f"2026_{g['week']:02d}_") for g in selected):
        raise ValueError("invalid test inventory")
    ids = {g["game_id"] for g in selected}
    ledger, _ = offensive_inputs.offensive_ledger(
        (r for r in rows if r["game_id"] in ids), completed_games=selected
    )
    ledger["provenance"] = {"season": 2026}
    return ledger


def recent(raw):
    record = json.loads(pinned("docs/audits/2026-12-30-qb-season-links.json", RECENT))
    refs = record["sources"]

    def observed(kind):
        return aware_time(refs[kind]["retrieval"]["data"])

    receipts = {}
    for name in ("schedules", "pbp", "weekly_rosters"):
        item = replay(raw, refs[name]["receipt"])
        if (
            item["source"]["kind"] != name
            or item["source"]["season"] != 2026
            or item["objects"]["raw"] != refs[name]["raw"]
            or item["retrieval"] != refs[name]["retrieval"]
        ):
            raise ValueError("source mismatch")
        receipts[name] = item
    schedule = receipts["schedules"]["audit"]["games"]
    fields = pregame_followup.COLUMNS
    plays = ({k: r[k] for k in fields} for r in _rows(raw.read(refs["pbp"]["raw"]), fields))
    sides, games = season.confirm(
        schedule, plays, aware_time(record["game_cutoff"]), observed("schedules"), observed("pbp")
    )
    if sha256(json_bytes(sorted(games))) != record["games_sha256"]:
        raise ValueError("game inventory changed")
    selected = [dict(schedule[g], game_id=g) for g in sorted(games)]
    ledger = test_ledger(offensive_inputs._rows(raw.read(refs["pbp"]["raw"])), selected)
    test_sides = [s for s in sides if 11 <= int(s.game_id.split("_")[1]) <= 16]
    roster, audit = join_roster_evidence(
        _rows(raw.read(refs["weekly_rosters"]["raw"]), WEEKLY_ROSTER_COLUMNS),
        season=2026,
        team_games=test_sides,
        season_teams=receipts["schedules"]["audit"]["teams"],
        workloads=ledger["observed_player_games"],
        retrieved_at=observed("weekly_rosters"),
    )
    if audit["team_games_without_roster_rows"]:
        raise ValueError("missing weekly roster")
    return window(ledger, roster, test_sides, 2026, training=False)


def run():
    pinned("docs/QB_MOVER_DESIGN.md", PLAN)
    config = json.loads(pinned("config/multiseason-inputs-v1.json", ARCHIVE))
    raw = SnapshotStore(pregame_pairs.LOCAL)
    derived = SnapshotStore(Path("data/derived/offensive-inputs"))
    train, test = {}, {}
    audit = {}
    for year in (2024, 2025):
        refs = config["input_reports"]["seasons"][str(year)]
        ledger, roster, sides, _ = load_evidence(
            raw,
            derived,
            refs["offensive"],
            refs["weekly_rosters"],
            cutoff=aware_time(config["evidence_cutoff"]),
            legacy=year == 2024,
        )
        train[year], audit[f"train_{year}"] = window(ledger, roster, sides, year, training=True)
        if year == 2025:
            test[year], audit["test_2025"] = window(ledger, roster, sides, year, training=False)
    test[2026], audit["test_2026"] = recent(raw)
    splits, windows, players = {}, {}, []
    for year in (2025, 2026):
        a, b = train[year - 1], test[year]
        info, strata, labels = cohort.split(a, b, year)
        splits[str(year)] = info
        windows[year] = (a, b, strata, labels)
        players.append(set(labels))
    return dict(
        kind="qb-mover-counts-v1",
        design_sha256=PLAN,
        archive_sha256=ARCHIVE,
        recent_sha256=RECENT,
        code={p.name: sha256(p.read_bytes()) for p in map(Path, (__file__, cohort.__file__))},
        audit=audit,
        windows=splits,
        overlap_movers=len(set.intersection(*players)),
        planning_target=cohort.target(),
        ranking_ready=False,
        qualification_granted=False,
    ), windows


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()[0]).decode(), end="")
