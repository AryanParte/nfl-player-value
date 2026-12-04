"""Descriptive paired failure diagnosis; no fitting, selection or changed gates."""

import argparse
from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.analyze_family_controls import average_variance, coordinate, precision_reasons
from scripts.capacity_study import read_result
from scripts.diagnose_archived_variance import ratio_variance_parts


def analyze(store, digest):
    manifest, _ = read_result(store, digest)
    plan, findings = manifest["plan"], {}
    for target in plan["targets"]:
        rows = [
            json.loads(store.read(manifest["objects"][f"{target}/{j}"]))["record"]
            for j in range(plan["trials"])
        ]
        complete = [r for r in rows if r["status"] == "complete"]
        mse = manifest["summaries"][f"response8/{target}"]["mse_per_coordinate"]
        selected = {}
        if mse is not None:
            for label, group in (("mean", range(8)), ("cdf", range(8, 24))):
                choices = [b * 24 + j for b in range(3) for j in group]
                selected[label] = max(choices, key=lambda j: (mse[j], -j))
        variants = {}
        for variant in plan["variants"]:
            failures, counts = Counter(), Counter()
            for row in complete:
                reasons = precision_reasons(row["assessments"][variant], 8, [1, 0.7, 1.4])
                counts["precision_failures"] += bool(reasons["failed_coordinates"])
                for key in ("any_point_outside", "any_interval_wholly_outside"):
                    counts[key] += reasons[key]
                failures.update(
                    f"{p['prior_block']}/{p['quantity']}/{p['contrast']}"
                    for p in reasons["failed_coordinates"]
                )
            diagnostics = {}
            for label, j in selected.items():
                pos = coordinate(8, [1, 0.7, 1.4], j)
                variance = [
                    ratio_variance_parts(
                        r["coarse"][variant], r["correction"], pos["denominator"], pos["coordinate"]
                    )
                    for r in complete
                ]
                diagnostics[label] = dict(
                    coordinate=pos,
                    variance=average_variance(variance),
                    training_energy_means={
                        key: float(np.mean([r["diagnostics"][variant][key][j] for r in complete]))
                        for key in (
                            "response_energy",
                            "projection_residual_energy",
                            "regularized_response_residual_energy",
                        )
                    },
                )
            variants[variant] = dict(
                summary=manifest["summaries"][f"{variant}/{target}"],
                precision_failure_diagnosis=dict(
                    **counts, coordinate_failure_counts=dict(failures)
                ),
                diagnostics=diagnostics,
            )
        findings[str(target)] = dict(
            shared_construction_failures=dict(
                Counter(
                    r.get("failed_stage", r["status"]) for r in rows if r["status"] != "complete"
                )
            ),
            shared_work_range=[
                min(r["work"]["total"] for r in rows if "work" in r),
                max(r["work"]["total"] for r in rows if "work" in r),
            ]
            if any("work" in r for r in rows)
            else None,
            selected_coordinates_scope="posthoc_worst_response8_MSE_same_coordinate_all_variants",
            variants=variants,
        )
    return dict(
        report_id=digest,
        decision_unchanged=manifest["decision"],
        findings=findings,
        interpretation="descriptive_training_and_delta_variance_not_new_intervals_or_fresh_trials",
        analysis_sha256=sha256(
            json_bytes(
                {
                    p: sha256(Path(p).read_bytes())
                    for p in (
                        "scripts/analyze_control_capacity.py",
                        "scripts/analyze_family_controls.py",
                        "scripts/diagnose_archived_variance.py",
                    )
                }
            )
        ),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path)
    parser.add_argument("report_id")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    result = analyze(EvidenceStore(args.store, compare=True), args.report_id)
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
