"""Descriptive signed variance accounting; does not select or modify an estimator."""

import argparse
from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.ingestion import sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.analyze_family_controls import coordinate, precision_reasons
from scripts.inner_residual_study import decode, read_result


def variance_parts(row, position):
    """Delta-method diagnosis with the observed joint mass; never new bounds."""
    pieces = [np.asarray(row[key], float) for key in ("anchor", "residual", "correction")]
    if any(a.ndim != 2 or a.shape != pieces[0].shape for a in pieces) or len(pieces[0]) < 2:
        raise ValueError("complete paired anchor/residual/correction replicates required")
    total = sum(pieces)
    k, d = position["coordinate"], position["denominator"]
    center = total.mean(axis=0)
    if not np.isfinite(total).all() or center[d] <= 0:
        raise ValueError("finite complete functionals and positive own mean mass required")
    ratio = center[k] / center[d]
    influence = np.stack([(a[:, k] - ratio * a[:, d]) / center[d] for a in pieces], axis=1)
    covariance = np.cov(influence, rowvar=False, ddof=1) / len(total)
    names = ("anchor", "residual", "correction")
    terms = {name: float(covariance[i, i]) for i, name in enumerate(names)}
    for i in range(3):
        for j in range(i + 1, 3):
            terms[f"twice_{names[i]}_{names[j]}"] = float(2 * covariance[i, j])
    variance = float(np.var(influence.sum(axis=1), ddof=1) / len(total))
    if not np.isclose(sum(terms.values()), variance, rtol=1e-10, atol=1e-16):
        raise ValueError("signed variance terms fail conservation")
    baseline = np.asarray(row["coarse"]["selected8"], float) + pieces[2]
    bcenter = baseline.mean(axis=0)
    if bcenter[d] <= 0:
        raise ValueError("baseline mean mass is nonpositive")
    binfluence = (baseline[:, k] - (bcenter[k] / bcenter[d]) * baseline[:, d]) / bcenter[d]
    return dict(
        variance=variance,
        baseline_variance=float(np.var(binfluence, ddof=1) / len(baseline)),
        signed_terms=terms,
    )


def average_parts(rows, position):
    if not rows:
        return None
    values, failures = [], Counter()
    for row in rows:
        try:
            values.append(variance_parts(row, position))
        except ValueError as error:
            failures[str(error)] += 1
    if not values:
        return dict(analyzed=0, failed=dict(failures))
    terms = {
        k: float(np.mean([v["signed_terms"][k] for v in values])) for k in values[0]["signed_terms"]
    }
    total = float(np.mean([v["variance"] for v in values]))
    comparator = float(np.mean([v["baseline_variance"] for v in values]))
    return dict(
        analyzed=len(values),
        failed=dict(failures),
        mean_variance=total,
        baseline_mean_variance=comparator,
        variance_ratio=total / comparator if comparator > 0 else None,
        signed_terms=terms,
        signed_fractions={k: v / total if total > 0 else None for k, v in terms.items()},
    )


def analyze(store, digest):
    manifest, _ = read_result(store, digest)
    plan, findings = manifest["plan"], {}
    n, masses = 8, [1.0, 0.7, 1.4]
    stored = sum(p.stat().st_size for p in store.root.rglob("*") if p.is_file())
    for target in plan["targets"]:
        rows = [
            decode(store, manifest["objects"][f"{target}/{j}"])["record"]
            for j in range(plan["trials"])
        ]
        variants = {}
        for variant in plan["variants"]:
            counts, failures, priors, assessments = Counter(), Counter(), Counter(), Counter()
            for row in rows:
                if row["status"] == "failed" and row.get("failed_stage") == variant:
                    counts["assessed_but_operationally_failed"] += bool(
                        row.get("assessments", {}).get(variant)
                    )
                assessment = row.get("assessments", {}).get(variant)
                if not assessment:
                    assessments[row.get("error", row["status"])] += 1
                    continue
                if assessment["status"] != "complete":
                    assessments[assessment["error"]] += 1
                    continue
                reasons = precision_reasons(assessment, n, masses)
                counts["precision_failures"] += bool(reasons["failed_coordinates"])
                counts["any_point_outside"] += reasons["any_point_outside"]
                counts["any_interval_wholly_outside"] += reasons["any_interval_wholly_outside"]
                failures.update(
                    f"{p['prior_block']}/{p['quantity']}/{p['contrast']}"
                    for p in reasons["failed_coordinates"]
                )
                priors.update(
                    str(b) for b in {p["prior_block"] for p in reasons["failed_coordinates"]}
                )
            variants[variant] = dict(
                summary=manifest["summaries"][f"{variant}/{target}"],
                precision_counts=dict(counts),
                failing_coordinates=dict(failures),
                prior_failure_counts=dict(priors),
                unavailable_assessments=dict(assessments),
            )
        mse = manifest["summaries"][f"inner_residual/{target}"]["mse_per_coordinate"]
        diagnostics = {}
        if mse is not None:
            for label, group in (("mean", range(n)), ("cdf", range(n, 3 * n))):
                choices = [b * 3 * n + j for b in range(3) for j in group]
                pos = coordinate(n, masses, max(choices, key=lambda j: (mse[j], -j)))
                diagnostics[label] = dict(
                    coordinate=pos,
                    variance=average_parts(
                        [
                            r
                            for r in rows
                            if all(k in r for k in ("anchor", "residual", "correction"))
                        ],
                        pos,
                    ),
                )
        work = [r["work"]["total"] for r in rows if "work" in r]
        standalone = [r["standalone_target_calls"] for r in rows if "standalone_target_calls" in r]
        findings[str(target)] = dict(
            numerical_coverage_interpretable=all(r["status"] != "unattempted" for r in rows),
            shared_statuses=dict(Counter(r["status"] for r in rows)),
            shared_failures=dict(Counter(r["error"] for r in rows if "error" in r)),
            shared_target_calls=sum(work),
            maximum_shared_target_calls=max(work, default=0),
            maximum_standalone_target_calls=max(standalone, default=0),
            variants=variants,
            descriptive_worst_coordinates=diagnostics,
        )
    return dict(
        report_id=digest,
        plan_sha256=manifest["plan_sha256"],
        source_sha256=manifest["source_sha256"],
        code_revision=manifest["code_revision"],
        diagnostic_source_sha256=sha256(Path(__file__).read_bytes()),
        semantic_verification=True,
        decision_unchanged=manifest["decision"],
        independent_trials_added=0,
        stored_bytes=stored,
        findings=findings,
        limitations=[
            "Within-construction arms share fit, pilot and correction; outcomes are paired.",
            "Worst coordinates and covariance decompositions are descriptive, not new selection rules.",
            "Delta-method decomposition is not a replacement for the frozen Fieller/Student bounds.",
            "Numerical known answers do not establish NFL attribution or player-level calibration.",
            "With unattempted trials, requested-denominator coverage is operational accounting; its nominal binomial interval is not a calibration claim.",
        ],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json.dumps(analyze(EvidenceStore(args.store), args.digest), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
