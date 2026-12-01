"""Failure-inclusive powered-study analysis, bounded to one case's compact arrays."""

import argparse
from collections import Counter
import json
import socket
import sys

import numpy as np

from analyze_confirmation import coverage_intervals
from analyze_mode_preflight import HELPERS
from nfl_value.ingestion import SnapshotStore
from nfl_value.powered_reference import forbid_network, read_manifest, validated_batches


def retain(record, batch, size):
    fields = (
        "status",
        "entropy",
        "precision_passed",
        "simultaneous_covered",
        "marginal_covered",
        "wrong_endpoints_rejected",
        "bounds",
        "coarse",
        "correction",
        "plain_coarse",
        "plain_assessment",
        "error",
    )
    return dict(
        {k: record[k] for k in fields if k in record},
        batch=batch,
        local_trial=record["trial"],
        trial=batch * size + record["trial"],
        mode_count=len(record.get("fit_trace", {}).get("discovered_modes", [])),
        solver=record.get("fit", {}).get("control_svd", {}),
        target_calls=record.get("work", {}).get("total", 0),
    )


def summarize(rows, parent):
    groups = {}
    for r in rows:
        g = groups.setdefault(str(r["mode_count"]), dict(requested=0, precise=0, joint_covered=0))
        g["requested"] += 1
        g["precise"] += bool(r.get("precision_passed", False))
        g["joint_covered"] += bool(r.get("simultaneous_covered", False))
    raw = HELPERS["raw_estimator_diagnostics"](rows)
    ratios = None
    if raw["adjusted"]["rmse"] is not None and raw["plain"]["rmse"] is not None:
        ratios = [
            float(a / b) if b else None
            for a, b in zip(raw["adjusted"]["rmse"], raw["plain"]["rmse"])
        ]
    failures, fallbacks, misses = [], [], []
    for r in rows:
        identity = {
            k: r[k] for k in ("batch", "local_trial", "trial", "entropy", "status", "mode_count")
        }
        if not r.get("precision_passed", False):
            failures.append(
                dict(
                    identity,
                    bounds=r.get("bounds"),
                    solver=r["solver"],
                    error=r.get("error"),
                    joint_covered=r.get("simultaneous_covered", False),
                )
            )
        if r["solver"].get("fallback") is True:
            fallbacks.append(
                dict(
                    identity,
                    solver=r["solver"],
                    precise=r.get("precision_passed", False),
                    joint_covered=r.get("simultaneous_covered", False),
                )
            )
        if not r.get("simultaneous_covered", False):
            misses.append(identity)
    maximum_errors = []
    for r in rows:
        if "coarse" not in r or "correction" not in r:
            continue
        avg = (np.asarray(r["coarse"]) + np.asarray(r["correction"])).mean(axis=0)[:7]
        if np.isfinite(avg).all() and avg[0] > 0:
            maximum_errors.append(np.abs(np.r_[avg[0], avg[1:] / avg[0]] - HELPERS["TRUTH"]))
    return dict(
        coverage_intervals=coverage_intervals(rows),
        raw_errors=raw,
        adjusted_to_plain_rmse=ratios,
        maximum_absolute_point_error=np.max(maximum_errors, axis=0).tolist()
        if maximum_errors
        else None,
        precision_decomposition=HELPERS["known_gate_decomposition"](rows, parent),
        isolated_wrong_endpoints=HELPERS["isolated_wrong_endpoint_diagnostics"](
            rows, parent["reference_endpoint_cdf_tolerance"]
        ),
        solver_counts=dict(Counter(r["solver"].get("driver", "unavailable") for r in rows)),
        mode_groups=groups,
        target_calls=sum(r["target_calls"] for r in rows),
        precision_failures=failures,
        verified_fallbacks=fallbacks,
        joint_misses=misses,
        group_caveat="Post hoc descriptive mechanisms, never selectable subsets or changed acceptance gates.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store")
    parser.add_argument("report_id")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    output = SnapshotStore(args.store)
    m = read_manifest(output, args.report_id)
    audit = dict(
        report_id=args.report_id,
        manifest=m,
        cases={},
        numerical_certified=False,
        ranking_ready=False,
    )
    rows = []
    for entry, case in validated_batches(output, args.report_id):
        rows.extend(
            retain(r, entry["batch"], m["plan"]["trials_per_batch"]) for r in case["records"]
        )
        print(
            f"analyzed case {entry['target']} batch {entry['batch']}", file=sys.stderr, flush=True
        )
        if entry["batch"] == m["plan"]["batches"] - 1:
            audit["cases"][str(entry["target"])] = summarize(rows, m["parent_plan"])
            rows = []
    # Reaching here exhausts semantic validation, including the global decision.
    print(json.dumps(audit, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
