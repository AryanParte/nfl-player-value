"""Descriptive full-family pilot-versus-evaluation diagnosis; never changes a gate."""

import argparse
from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np
from scipy.stats import binomtest

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.allocation_study import read_result
from scripts.analyze_cubic_controls import component_variance, average_components
from scripts.analyze_family_controls import average_variance, coordinate, precision_reasons
from scripts.diagnose_archived_variance import ratio_variance_parts
from scripts.family_study import expected_family


def losses(record, variant, contrasts, masses):
    """Pilot 1/n surrogate and observed coarse ratio variance in tolerance units."""
    _, den, tolerances, columns, _ = expected_family(contrasts, masses)
    a, b = np.asarray(record["coarse"][variant]), np.asarray(record["correction"])
    if a.ndim != 2 or a.shape != b.shape or len(a) < 2:
        raise ValueError("complete paired replicates required")
    center = (a + b).mean(axis=0)
    normalizers = center[np.asarray(den)[columns]]
    if not np.isfinite(a).all() or not np.isfinite(b).all() or np.any(normalizers <= 0):
        raise ValueError("finite replicates and positive own mean masses required")
    ratio = center[columns] / normalizers
    residual = (a[:, columns] - a[:, np.asarray(den)[columns]] * ratio) / normalizers
    observed = np.var(residual, axis=0, ddof=1) / len(a) / tolerances**2
    e = record["components"]
    scores, counts = (
        np.asarray(e["family_allocation"]["scores"]),
        np.asarray(e["allocations"][variant]),
    )
    if scores.shape != (len(counts), len(columns)) or np.any(counts <= 0):
        raise ValueError("full-family allocation dimensions differ")
    predicted = np.sum(scores / counts[:, None], axis=0) / len(a)
    if not np.isfinite(predicted).all() or np.any(predicted < 0):
        raise ValueError("finite nonnegative pilot losses required")
    return dict(predicted=predicted.tolist(), observed=observed.tolist())


def component_evidence(record, variant, position):
    # Reuse the independently tested signed covariance decomposition with one arm.
    e = record["components"]
    adapted = {
        **record,
        "components": {
            **e,
            "coarse_components": e["coarse_components"][variant],
            "allocation": {"counts": e["allocations"][variant]},
        },
    }
    return component_variance(adapted, variant, [variant], position)


def analyze(store, digest):
    manifest, _ = read_result(store, digest)
    plan, findings = manifest["plan"], {}
    n, masses = 8, [1.0, 0.7, 1.4]
    for target in plan["targets"]:
        rows = [
            json.loads(store.read(manifest["objects"][f"{target}/{j}"]))["record"]
            for j in range(plan["trials"])
        ]
        complete = [r for r in rows if r["status"] == "complete"]
        mse = manifest["summaries"][f"family_max/{target}"]["mse_per_coordinate"]
        selected = {}
        if mse is not None:
            for label, group in (("mean", range(n)), ("cdf", range(n, 3 * n))):
                choices = [b * 3 * n + j for b in range(len(masses)) for j in group]
                selected[label] = coordinate(n, masses, max(choices, key=lambda j: (mse[j], -j)))
        variants = {}
        for variant in plan["variants"]:
            failures, counts, prior_failures = Counter(), Counter(), Counter()
            for row in complete:
                reasons = precision_reasons(row["assessments"][variant], n, masses)
                counts["precision_failures"] += bool(reasons["failed_coordinates"])
                for key in ("any_point_outside", "any_interval_wholly_outside"):
                    counts[key] += reasons[key]
                failures.update(
                    f"{p['prior_block']}/{p['quantity']}/{p['contrast']}"
                    for p in reasons["failed_coordinates"]
                )
                prior_failures.update(
                    str(b) for b in {p["prior_block"] for p in reasons["failed_coordinates"]}
                )
            diagnostics = {}
            for label, pos in selected.items():
                diagnostics[label] = dict(
                    coordinate=pos,
                    variance=average_variance(
                        [
                            ratio_variance_parts(
                                r["coarse"][variant],
                                r["correction"],
                                pos["denominator"],
                                pos["coordinate"],
                            )
                            for r in complete
                        ]
                    ),
                    proposal_components=average_components(
                        [component_evidence(r, variant, pos) for r in complete]
                    ),
                )
            ll = [losses(r, variant, n, masses) for r in complete]
            variance_loss = {}
            for kind in ("predicted", "observed"):
                values = np.asarray([r[kind] for r in ll])
                variance_loss[kind] = (
                    dict(
                        mean_per_coordinate=values.mean(axis=0).tolist(),
                        mean_sum=float(values.sum(axis=1).mean()),
                        mean_max=float(values.max(axis=1).mean()),
                    )
                    if len(values)
                    else None
                )
            summary = manifest["summaries"][f"{variant}/{target}"]
            intervals = [
                list(
                    binomtest(int(k), plan["trials"]).proportion_ci(
                        confidence_level=0.95, method="exact"
                    )
                )
                for k in summary["marginal_covered"]
            ]
            variants[variant] = dict(
                summary=summary,
                marginal_pointwise_intervals95=intervals,
                precision_failure_diagnosis=dict(
                    **counts,
                    coordinate_failure_counts=dict(failures),
                    prior_block_failures=dict(prior_failures),
                ),
                count_patterns=dict(
                    Counter(
                        ",".join(map(str, r["components"]["allocations"][variant]))
                        for r in complete
                    )
                ),
                pilot_vs_evaluation_variance=variance_loss,
                diagnostics=diagnostics,
            )
        findings[str(target)] = dict(
            shared_construction_failures=dict(
                Counter(
                    r.get("failed_stage", r["status"]) for r in rows if r["status"] != "complete"
                )
            ),
            allocation_agreement={
                f"{a}/{b}": sum(
                    r["components"]["allocations"][a] == r["components"]["allocations"][b]
                    for r in complete
                )
                for a, b in (
                    ("selected8", "family_sum"),
                    ("selected8", "family_max"),
                    ("family_sum", "family_max"),
                )
            },
            shared_work_range=[
                min(r["work"]["total"] for r in rows if "work" in r),
                max(r["work"]["total"] for r in rows if "work" in r),
            ]
            if any("work" in r for r in rows)
            else None,
            standalone_work_range=[
                min(r["standalone_target_evaluations_per_method"] for r in complete),
                max(r["standalone_target_evaluations_per_method"] for r in complete),
            ]
            if complete
            else None,
            variants=variants,
        )
    files = (
        "scripts/analyze_family_allocation.py",
        "scripts/analyze_cubic_controls.py",
        "scripts/analyze_family_controls.py",
        "scripts/diagnose_archived_variance.py",
    )
    return dict(
        report_id=digest,
        decision_unchanged=manifest["decision"],
        findings=findings,
        scope="descriptive_pilot_loss_and_saved_variance_same_posthoc_candidate_coordinate_all_arms_not_selection_or_calibration",
        independent_trials_added=0,
        analysis_sha256=sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in files})),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path)
    parser.add_argument("report_id")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(
        json.dumps(
            analyze(EvidenceStore(args.store, compare=True), args.report_id),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
