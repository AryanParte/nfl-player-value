"""Replay the December 26 chart audit offline. Output aggregate diagnostics only."""

import json
from pathlib import Path
import re
import socket

from nfl_value.continuous_cli import load_context
from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from scripts import chart_timing as charts
from scripts import chart_sensitivity as sensitivity
from scripts.qb_allocation_study import pinned
from scripts.qb_support_study import PLAN


def run():
    design = pinned(
        "docs/QB_CHART_TIMING_DESIGN.md",
        "3e942015e033cb568aebb49bae2cd27402d7f44e829c84a99388741da5a0a050",
    )
    sources = re.findall(r"^- `([0-9a-f]{64})`$", design.decode(), re.M)
    raw = SnapshotStore("data/raw/source-snapshots")
    inputs = SnapshotStore("data/derived/offensive-inputs")
    plan = json.loads(
        pinned(PLAN, "c3c344da3f999af64240fc69bb085ea49fc7aacfc43d9eefb25ebbf77d0da869")
    )
    ctx = load_context(raw, inputs, SnapshotStore("data/derived/multiseason"), plan)
    parent = ctx["parent"]
    cutoff = aware_time(parent["evidence_cutoff"])
    target = parent["input_reports"]["depth_charts"]
    season = parent["input_reports"]["seasons"]["2026"]
    _, evidence, games, _ = load_evidence(
        raw, inputs, season["offensive"], season["weekly_rosters"], cutoff=cutoff
    )
    weights = charts.cell_weights(games)
    if (
        len(set(sources)) != 6
        or target not in sources
        or len(games) != 244
        or len({g.team_id for g in games}) != 32
        or {g.game_id for g in games} != {p["game_id"] for p in ctx["current"]}
        or len(ctx["values"]) != 57
        or len(ctx["current"]) != 8996
    ):
        raise ValueError("frozen timing cohort differs")
    receipts, objects = [], {}
    for ref in sources:
        source = replay(raw, ref)
        fetched = max(map(aware_time, source["retrieval"].values()))
        if (
            source["source"]["kind"] != "depth_charts"
            or source["source"]["season"] != 2026
            or fetched > cutoff
        ):
            raise ValueError("wrong depth chart or cutoff")
        receipts.append((ref, fetched, aware_time(source["retrieval"]["data"])))
        objects[ref] = source["objects"]["raw"]

    def read(ref):
        return _rows(raw.read(objects[ref]), {"pos_grp"})

    reference = charts.chart(games, read(target))
    views = {
        "primary": reference,
        "day_before": charts.chart(games, read(target), 24),
        "two_days_before": charts.chart(games, read(target), 48),
        "receipt_before_kickoff": charts.as_recorded(games, receipts, read),
    }
    results = {}
    for name, side in views.items():
        view = charts.reconcile(reference, side)
        results[name] = {
            "membership": {
                role: charts.compare(weights, reference, view, role) for role in charts.ROLES
            },
            "qb": sensitivity.evaluate(
                ctx, evidence, games, cutoff, view, reference=name == "primary"
            ),
        }
    return {
        "design_sha256": sha256(design),
        "code": {
            path.name: sha256(path.read_bytes())
            for path in [Path(__file__), Path(charts.__file__), Path(sensitivity.__file__)]
        },
        "parent": plan["parent_report"],
        "archive_chart": target,
        "receipts": {
            ref: {"raw": objects[ref], "retrieved_by": when.isoformat(), "data_at": at.isoformat()}
            for ref, when, at in receipts
        },
        "archive_cutoff": cutoff.isoformat(),
        "team_games": len(games),
        "results": results,
        "ranking_ready": False,
        "retrospective": True,
    }


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
