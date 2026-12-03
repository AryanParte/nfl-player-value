"""Descriptive full-family failure analysis; never changes a stored decision."""

import argparse
import json
from pathlib import Path
import socket
from collections import Counter

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.replicated_reference import functional_check
from scripts.diagnose_archived_variance import ratio_variance_parts
from scripts.family_study import expected_family, read_result


def coordinate(contrasts, masses, error_index):
    _, denominators, _, columns, _ = expected_family(contrasts, masses)
    if type(error_index) is not int or not 0 <= error_index < len(columns):
        raise ValueError("in-range full-family error coordinate required")
    value = columns[error_index]
    return dict(
        coordinate=value,
        denominator=denominators[value],
        prior_block=error_index // (3 * contrasts),
        quantity=("mean_sd", "lower_cdf", "upper_cdf")[(error_index // contrasts) % 3],
        contrast=error_index % contrasts,
    )


def average_variance(records):
    if not records:
        return None
    terms = {
        k: float(np.mean([r["variance_terms"][k] for r in records]))
        for k in ("coarse", "correction", "twice_covariance")
    }
    total = float(np.mean([r["delta_method_standard_error"] ** 2 for r in records]))
    if not np.isclose(sum(terms.values()), total, rtol=1e-10, atol=1e-15):
        raise ValueError("average variance fails signed conservation")
    return dict(
        complete_records=len(records),
        rms_standard_error=float(np.sqrt(total)),
        mean_variance_terms=terms,
        fractions={k: v / total if total > 0 else None for k, v in terms.items()},
    )


def precision_reasons(assessment, contrasts, masses):
    """Describe frozen-limit failures without replacing the confidence sets."""
    expected, _, tolerances, columns, _ = expected_family(contrasts, masses)
    bounds = {k: np.asarray(assessment["bounds"][k], float) for k in ("estimate", "low", "high")}
    if any(v.shape != expected.shape or not np.isfinite(v).all() for v in bounds.values()):
        raise ValueError("complete finite declared bounds required for diagnosis")
    if np.any(bounds["high"] < bounds["low"]):
        raise ValueError("reversed numerical confidence bounds")
    truth = expected[columns]
    _, discrepancy = functional_check({k: v[columns] for k, v in bounds.items()}, truth, tolerances)
    failed = np.flatnonzero(discrepancy > tolerances)
    return dict(
        failed_coordinates=[coordinate(contrasts, masses, int(i)) for i in failed],
        any_point_outside=bool(np.any(np.abs(bounds["estimate"][columns] - truth) > tolerances)),
        any_interval_wholly_outside=bool(
            np.any(
                (bounds["low"][columns] > truth + tolerances)
                | (bounds["high"][columns] < truth - tolerances)
            )
        ),
    )


def analyze(store, digest):
    manifest, _ = read_result(store, digest)
    p = manifest["plan"]
    findings = {}
    for target in p["targets"]:
        n = 2 if target < 18 else len(p["family"]["contrasts"])
        masses = [1.0] if target < 18 else p["family"]["masses"]
        candidate = manifest["summaries"][f"full_family/{target}"]
        mse = candidate["mse_per_coordinate"]
        selected = {}
        if mse is not None:
            for label, group in (("mean", range(n)), ("cdf", range(n, 3 * n))):
                choices = [b * 3 * n + j for b in range(len(masses)) for j in group]
                index = max(choices, key=lambda j: (mse[j], -j))
                selected[label] = coordinate(n, masses, index)
        arms = {}
        for arm in p["arms"]:
            variance = {key: dict(controlled=[], plain=[]) for key in selected}
            selected_blocks, active_counts, work, failures = Counter(), Counter(), [], Counter()
            precision_counts, failing_coordinates = Counter(), Counter()
            for batch in range(p["trials"] // 8):
                obj = json.loads(store.read(manifest["objects"][f"{arm}/{target}/{batch}"]))
                for row in obj["records"]:
                    if "work" in row:
                        work.append(row["work"]["total"])
                    if row["status"] != "complete":
                        failures[row.get("error", row["status"])] += 1
                        continue
                    reasons = precision_reasons(row["assessment"], n, masses)
                    precision_counts["failed_trials"] += bool(reasons["failed_coordinates"])
                    for key in ("any_point_outside", "any_interval_wholly_outside"):
                        precision_counts[key] += reasons[key]
                    failing_coordinates.update(
                        f"{pos['prior_block']}/{pos['quantity']}/{pos['contrast']}"
                        for pos in reasons["failed_coordinates"]
                    )
                    if arm == "full_family":
                        basis = row["fit"]["family_basis"]
                        for component in basis["selections"]:
                            active_counts[len(component["indices"])] += 1
                            selected_blocks.update(
                                str(basis["identities"][i][0]) for i in component["indices"]
                            )
                    for label, pos in selected.items():
                        for kind, key in (("controlled", "coarse"), ("plain", "plain_coarse")):
                            variance[label][kind].append(
                                ratio_variance_parts(
                                    row[key],
                                    row["correction"],
                                    pos["denominator"],
                                    pos["coordinate"],
                                )
                            )
            arms[arm] = dict(
                summary=manifest["summaries"][f"{arm}/{target}"],
                failed_reasons=dict(failures),
                precision_failure_diagnosis=dict(
                    **precision_counts,
                    coordinate_failure_counts=dict(failing_coordinates),
                    coordinate_key="zero-based prior block / quantity / contrast",
                ),
                requested_work_total=sum(work),
                requested_work_range=[min(work), max(work)] if work else None,
                selected_prior_block_counts=dict(selected_blocks),
                selected_direction_count_frequency=dict(active_counts),
                variance={
                    label: {kind: average_variance(rows) for kind, rows in parts.items()}
                    for label, parts in variance.items()
                },
            )
        findings[str(target)] = dict(
            selected_coordinates=selected,
            selection_scope="posthoc_worst_candidate_mse_coordinates_same_coordinates_for_both_arms",
            arms=arms,
        )
    return dict(
        report_id=digest,
        decision_unchanged=manifest["decision"],
        findings=findings,
        interpretation="descriptive_delta_method_not_replacement_intervals_or_fresh_trials",
        analysis_sha256=sha256(
            json_bytes(
                {
                    name: sha256(Path(name).read_bytes())
                    for name in (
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
