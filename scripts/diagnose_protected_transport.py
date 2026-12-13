"""Posthoc allocation lower bounds; never fit or promote an estimator from outcomes."""

import argparse
from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.component_allocation import allocate
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.analyze_amortized_controls import divide
from scripts.protected_transport_study import read_result


def allocation_floor(arm, budget, minimum):
    """Best allowed counts conditional on observed variances, not a fresh pilot."""
    masses = np.asarray(arm["mixture_masses"], float)
    counts = np.asarray(arm["allocation"]["counts"])
    variances = np.asarray([term["residual"] for term in arm["diagnostic"]["terms"]], float)
    if (
        variances.ndim != 2
        or variances.shape[0] != len(masses)
        or counts.shape != masses.shape
        or not np.issubdtype(counts.dtype, np.integer)
        or counts.sum() != budget
        or np.any(counts < minimum)
        or np.any(counts & (counts - 1))
        or not np.isfinite(variances).all()
        or np.any(variances < 0)
        or not np.isfinite(masses).all()
        or np.any(masses <= 0)
        or not np.isclose(masses.sum(), 1, rtol=0, atol=1e-12)
    ):
        raise ValueError(
            "complete nonnegative variances, original masses and valid allocation required"
        )
    scores = masses**2 * variances.sum(axis=1)
    best = allocate(scores, budget, minimum) if np.any(scores) else counts.tolist()
    frozen = scores / counts
    floor = scores / np.asarray(best)
    if floor.sum() > frozen.sum() + 1e-12 * max(1, float(frozen.sum())):
        raise ValueError("posthoc lower bound exceeds feasible frozen allocation")
    return dict(
        frozen_counts=counts.tolist(),
        posthoc_counts=best,
        component_scores=scores.tolist(),
        frozen_component_energy=frozen.tolist(),
        posthoc_component_energy=floor.tolist(),
        frozen_energy=float(frozen.sum()),
        posthoc_energy=float(floor.sum()),
        usable_for_estimation=False,
    )


def diagnose(rows, budget, minimum):
    counts = dict(Counter(r["status"] for r in rows))
    if not rows or counts.get("complete", 0) != len(rows):
        return dict(status_counts=counts, complete_denominator_analysis_available=False)
    trials = []
    for row in rows:
        arms = {
            a: allocation_floor(row["arms"][a], budget, minimum) for a in ("baseline", "candidate")
        }
        trials.append(dict(trial=row["trial"], arms=arms))
    totals = {
        a: {
            kind: sum(t["arms"][a][kind] for t in trials)
            for kind in ("frozen_energy", "posthoc_energy")
        }
        for a in ("baseline", "candidate")
    }
    return dict(
        status_counts=counts,
        complete_denominator_analysis_available=True,
        totals=totals,
        trials=trials,
        candidate_floor_vs_frozen_baseline=divide(
            totals["candidate"]["posthoc_energy"], totals["baseline"]["frozen_energy"]
        ),
        candidate_floor_vs_baseline_floor=divide(
            totals["candidate"]["posthoc_energy"], totals["baseline"]["posthoc_energy"]
        ),
        estimator_changed=False,
        fresh_validation=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    m, rows = read_result(EvidenceStore(args.store), args.digest)
    # The frozen implementation uses this same integration budget/minimum for
    # both arms; this posthoc diagnostic does not modify either saved allocation.
    result = dict(
        report_id=args.digest,
        decision=m["decision"],
        diagnostic_source_sha256=sha256(Path(__file__).read_bytes()),
        interpretation="conditional_observed_variance_lower_bound_not_qmc_mse_or_validation",
        cases={i: diagnose(v, 2048, 32) for i, v in rows.items()},
        ranking_ready=False,
    )
    print(json.dumps({**result, "payload_sha256": sha256(json_bytes(result))}, indent=2))


if __name__ == "__main__":
    main()
