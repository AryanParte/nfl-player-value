"""Describe saved coarse/correction variability; never replace ratio confidence sets."""

import argparse
import json
from pathlib import Path
import socket

import numpy as np


def ratio_variance_parts(coarse, correction, denominator, coordinate):
    """Linearize each saved ratio at its own mean and retain the empirical covariance.

    This is a descriptive delta-method decomposition, not a confidence interval,
    an independence test, a new replicate, or a revised acceptance decision.
    """
    a, b = np.asarray(coarse, float), np.asarray(correction, float)
    if (
        a.ndim != 2
        or a.shape != b.shape
        or len(a) < 2
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or any(type(i) is not int or not 0 <= i < a.shape[1] for i in (denominator, coordinate))
        or denominator == coordinate
    ):
        raise ValueError("finite matched replicates and distinct in-range coordinates required")
    total = a + b
    mass = float(np.mean(total[:, denominator]))
    if not np.isfinite(mass) or mass <= 0:
        raise ValueError("positive own-block mean mass required")
    ratio = float(np.mean(total[:, coordinate]) / mass)
    z = np.column_stack([(x[:, coordinate] - ratio * x[:, denominator]) / mass for x in (a, b)])
    covariance = np.cov(z, rowvar=False, ddof=1) / len(a)
    total_variance = float(np.var(z.sum(axis=1), ddof=1) / len(a))
    terms = {
        "coarse": float(covariance[0, 0]),
        "correction": float(covariance[1, 1]),
        "twice_covariance": float(2 * covariance[0, 1]),
    }
    if not np.isfinite([ratio, total_variance, *terms.values()]).all() or not np.isclose(
        sum(terms.values()), total_variance, rtol=1e-10, atol=1e-15
    ):
        raise ValueError("variance decomposition is nonfinite or fails algebraic conservation")
    return {
        "replicates": len(a),
        "own_mean_mass": mass,
        "ratio_estimate": ratio,
        "delta_method_standard_error": float(np.sqrt(total_variance)),
        "variance_terms": terms,
        "variance_fractions": {
            k: v / total_variance if total_variance > 0 else None for k, v in terms.items()
        },
    }


def diagnose_case(record):
    result = {k: record[k] for k in ("name", "status", "numerical_valid", "ranking_ready")}
    if record["status"] != "complete":
        return {**result, "error": record.get("error"), "decomposition": None}
    a, b, plain = (np.asarray(record[k], float) for k in ("coarse", "correction", "plain_coarse"))
    n, width = record["contrasts"], 1 + 3 * record["contrasts"]
    result["decomposition"] = {}
    # Preserve declared integrand order, not sorted JSON prior keys.
    for k, shift in enumerate(record["shifts"]):
        group = {}
        for quantity, offset in (("mean_sd", 1), ("lower_cdf", 1 + n), ("upper_cdf", 1 + 2 * n)):
            i = record["diagnosis"][str(shift)][quantity]["worst_contrast_index"]
            coordinate, denominator = k * width + offset + i, k * width
            controlled = ratio_variance_parts(a, b, denominator, coordinate)
            paired = ratio_variance_parts(plain, b, denominator, coordinate)
            group[quantity] = {
                "contrast": record["contrast_labels"][i],
                "coordinate": coordinate,
                "denominator": denominator,
                "controlled": controlled,
                "paired_plain": paired,
            }
        result["decomposition"][str(shift)] = group
    return result


def main():
    from archived_reference import read_result
    from nfl_value.ingestion import sha256
    from nfl_value.powered_reference import EvidenceStore, forbid_network

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store")
    parser.add_argument("report_id")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    store = EvidenceStore(args.store, compare=True)
    manifest = read_result(store, args.report_id)
    print(
        json.dumps(
            {
                "report_id": args.report_id,
                "diagnostic_sha256": sha256(Path(__file__).read_bytes()),
                "scope": "posthoc_descriptive_variance_decomposition_not_acceptance_or_calibration",
                "independent_trials_added": 0,
                "ranking_ready": False,
                "cases": {
                    name: diagnose_case(json.loads(store.read(manifest["objects"][name])))
                    for name in manifest["plan"]["cases"]
                },
            },
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
