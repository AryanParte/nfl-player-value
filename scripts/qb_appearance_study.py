"""Offline comparison of QB participation evidence. Keep FTN output local."""

import json
from pathlib import Path
import socket

from nfl_value.defense_inputs import _rows as participation_rows, replay_defense_inputs
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.offensive_inputs import _rows as pbp_rows
from nfl_value.participation import PARTICIPATION_COLUMNS
from nfl_value.powered_reference import forbid_network
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from scripts import qb_appearance_bounds as bounds, qb_appearances as events
from scripts import qb_bounds_study as parent, qb_workload as workload

DESIGN = "69cd3c7dd1d26d8643ba7108a5e66dae96e04a0fb54ce118ba7df4fda299c3a2"
AUDIT = "ae143aea17ae6d30feb2aebf33bb63cf6123f0b40cf5f3f4b186de2dcbd644a2"
OFFENSE = "97363672ae959a88782a4fd459e5711eabfd1cccdcf9a83dae11047579b5e293"
WEEKLY = "6d3845dabb7e41a567115c47c2648b2ca4f4145fb970935aa3a35ed0fa9d9835"
LINEUPS = "62f3bfabba7ca58f1f4c3b3b9e3c8993b327ca96772ab232d63666e9819433c9"
SPLIT = "f447fc8a36ff59f968c62f56aaa5d03cea962156afb63800fd827e50afaf19fb"
CUTOFF = "2026-10-26T21:00:00+00:00"


def verified_inputs():
    if sha256(Path("docs/QB_APPEARANCE_DESIGN.md").read_bytes()) != DESIGN:
        raise ValueError("appearance design changed")
    recorded = Path("docs/audits/2026-12-21-qb-workload.json").read_bytes()
    if sha256(recorded) != AUDIT:
        raise ValueError("workload receipt changed")
    prior = parent.audit()
    if json_bytes(parent.compact(prior)) != recorded:
        raise ValueError("workload study no longer reproduces")
    return prior


def raw_body(raw, receipt):
    # Called only for the receipts just replayed by the source-specific builders.
    manifest = json.loads(raw.read(receipt, manifest=True))
    return raw.read(manifest["objects"]["raw"])


def training_rows(rows, model):
    """Pin the exact October training set before computing any comparisons."""
    ids = model["split_games"]["train"]
    training = [p for p in rows if p["week"] <= 10]
    if (
        model["input_reports"] != {"defensive": LINEUPS, "candidate": OFFENSE}
        or model["plan"]["train_through_week"] != 10
        or len(ids) != 131
        or len(set(ids)) != 131
        or len(training) != 15803
        or set(ids) != {p["game_id"] for p in training}
    ):
        raise ValueError("historical training cohort changed")
    return training


def compare(raw, meta, plays, sides, direct, extra):
    store = SnapshotStore("data/derived/defense-inputs")
    defense = replay_defense_inputs(raw, store, LINEUPS)
    receipts = defense["source_receipts"]
    if (
        defense["cutoff"] != meta["game_cohort_cutoff"]
        or {k: receipts[k] for k in ("schedules", "pbp")} != meta["source_receipts"]
    ):
        raise ValueError("historical receipts or cutoffs disagree")
    rich = json.loads(store.read(defense["objects"]["rich"]))
    model = json.loads(SnapshotStore("data/derived/defensive-model").read(SPLIT, manifest=True))
    selected = training_rows(rich["plays"], model)
    raw_rows = participation_rows(
        raw_body(raw, receipts["participation"]), PARTICIPATION_COLUMNS, compressed=False
    )
    comparison = events.paired(plays, sides, direct, extra, selected, raw_rows)
    if (comparison["games"], comparison["modeled_plays"]) != (131, 15803):
        raise ValueError("historical paired sample changed")
    return dict(
        comparison,
        report=LINEUPS,
        split_report=SPLIT,
        source_receipts=receipts,
        attribution=defense["attribution"],
        license=defense["derived_participation_license"],
        license_url=defense["license_url"],
    )


def audit():
    prior = verified_inputs()
    raw = SnapshotStore("data/raw/source-snapshots")
    inputs = SnapshotStore("data/derived/offensive-inputs")
    summaries = {}
    for yr, key, window in [
        (2024, "historical", "2024-18"),
        (2026, "current", "2026-archive"),
        (2025, None, None),
    ]:
        source = prior["sources"][key] if key else dict(offensive=OFFENSE, weekly_rosters=WEEKLY)
        cutoff = aware_time(prior["evidence_cutoff"] if key else CUTOFF)
        ledger, evidence, games, meta = load_evidence(
            raw,
            inputs,
            source["offensive"],
            source["weekly_rosters"],
            cutoff=cutoff,
            legacy=yr == 2024,
        )
        if ledger["provenance"]["season"] != yr:
            raise ValueError("wrong season")
        reference = (
            prior["windows"][window]
            if window
            else workload.analyze(ledger, evidence, games, yr, 18, cutoff)
        )
        plays = pbp_rows(raw_body(raw, meta["source_receipts"]["pbp"]))
        result, sides, direct, extra = bounds.study(
            ledger, evidence, games, cutoff, reference, plays
        )
        summaries[str(yr)] = dict(
            result,
            metadata={k: v for k, v in meta.items() if k != "roster_audit"},
            evidence_cutoff=cutoff.isoformat(),
        )
        if yr == 2025:
            paired = compare(raw, meta, ledger["plays"], sides, direct, extra)
    return dict(
        study="qb-positive-appearances-v1",
        design=DESIGN,
        parent=AUDIT,
        code={
            p.name: sha256(p.read_bytes())
            for p in (Path(__file__), Path(events.__file__), Path(bounds.__file__))
        },
        windows=summaries,
        historical_paired=paired,
        qualification_granted=False,
        scoring_changed=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(audit()).decode(), end="")
