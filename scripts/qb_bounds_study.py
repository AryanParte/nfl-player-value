"""Replay the frozen QB participation audit on archived inputs only."""

from collections import Counter
import argparse
import json
from pathlib import Path
import socket

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from scripts import qb_game_counts, qb_workload as workload

PARENT = "f53411d6685ddc9eced484db196fca69dc4aef2f0524273c736f933ec3eb254c"
DESIGN = "59027bf51b9ec0eeeb1f7f34168c35b651d8c55c6d70cb8a22ec07e40640d272"

FOLLOWUP = "82f74ca1a3abc1707f8df97a49988ae06a8ea0dbe5c0b5c9ab5e47326bf9cec0"


def summarize(window):
    rows = window["rows"]
    groups = {}
    for name, proven in (("proven", True), ("unproven", False)):
        players = [r for r in rows.values() if r["previous_proof"] is proven]
        scenarios = {}
        requirements = {}
        for scenario in workload.SCENARIOS:
            grid = {}
            requirements[scenario] = {}
            for m in workload.GRID:
                key = str(m)
                counts = Counter(
                    r["scenarios"][scenario]["grid"][key]["state"]
                    if r["status"] == "bounded"
                    else r["status"]
                    for r in players
                )
                grid[key] = dict(sorted(counts.items()))
                needs = Counter(
                    r["by_count"][scenario][key]["needed"]
                    if r["status"] == "bounded"
                    else r["status"]
                    for r in players
                )
                requirements[scenario][key] = dict(sorted(needs.items()))
            scenarios[scenario] = grid
        groups[name] = dict(players=len(players), scenarios=scenarios, requirements=requirements)
    return dict(
        **{k: v for k, v in window.items() if k != "rows"},
        groups=groups,
        rows_sha256=sha256(json_bytes(rows)),
    )


def audit():
    if sha256(Path("docs/QB_QUALIFICATION_BOUNDS.md").read_bytes()) != DESIGN:
        raise ValueError("study design differs")
    if sha256(Path("docs/QB_EVIDENCE_REQUIREMENTS.md").read_bytes()) != FOLLOWUP:
        raise ValueError("follow-up design differs")
    saved = json.loads(SnapshotStore("data/derived/qb-recovery").read(PARENT, manifest=True))
    if saved["experiment"] != "qb-dropback-recovery-v1":
        raise ValueError("unexpected archive")
    cutoff = aware_time(saved["evidence_cutoff"])
    sources = saved["input_reports"]
    evidence_refs = {}
    windows = {}
    for key, season, weeks in (("historical", 2024, (4, 8, 12, 18)), ("current", 2026, (4, 8, 18))):
        ledger, evidence, games, metadata = load_evidence(
            SnapshotStore("data/raw/source-snapshots"),
            SnapshotStore("data/derived/offensive-inputs"),
            sources[key],
            sources[key + "_roster"],
            cutoff=cutoff,
            legacy=key == "historical",
        )
        if json_bytes(metadata) != json_bytes(saved["source_provenance"][key]):
            raise ValueError("archive input provenance differs")
        evidence_refs[key] = {k: v for k, v in metadata.items() if k != "roster_audit"}
        for w in weeks:
            result = workload.analyze(ledger, evidence, games, season, w, cutoff)
            label = f"{season}-" + ("archive" if season == 2026 and w == 18 else str(w))
            if label == "2026-archive" and tuple(
                result[k] for k in ("games", "team_games", "players", "dropbacks", "proven")
            ) != (122, 244, 57, 8996, 23):
                raise ValueError("cohort differs from original QB archive")
            if label != "2026-archive" and result["through_week"] != w:
                raise ValueError("incomplete archived prefix")
            windows[label] = result
    return dict(
        scope="retrospective_qb_workload_bounds_v1",
        parent=PARENT,
        design=DESIGN,
        followup_design=FOLLOWUP,
        evidence_cutoff=saved["evidence_cutoff"],
        sources=evidence_refs,
        code={
            f.name: sha256(f.read_bytes())
            for f in (Path(__file__), Path(workload.__file__), Path(qb_game_counts.__file__))
        },
        windows=windows,
        ledger_changed=False,
        qualification_granted=False,
        ranking_ready=False,
    )


def compact(report):
    return dict(
        report,
        windows={label: summarize(w) for label, w in report["windows"].items()},
        full_sha256=sha256(json_bytes(report)),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compact", action="store_true")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    report = audit()
    print(json_bytes(compact(report) if args.compact else report).decode(), end="")
