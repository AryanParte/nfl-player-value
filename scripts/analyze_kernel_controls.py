"""Describe approximation capacity and independent residuals without selecting a repair."""

import argparse
import json
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.analyze_amortized_controls import diagnose_rows
from scripts.kernel_study import aggregate, read_result


def scalar_rescaling_diagnostic(terms):
    """Optimistic hindsight bound for ONE scalar; never a fitted estimator or new arm."""
    baseline, adjustment = terms["baseline"], terms["adjustment"]
    covariance = -terms["minus_twice_covariance"] / 2
    if not np.isfinite([baseline, adjustment, covariance]).all() or min(baseline, adjustment) < 0:
        raise ValueError("finite nonnegative variance required")
    if adjustment == 0 and covariance != 0:
        raise ValueError("nonzero covariance with constant adjustment")
    alpha = covariance / adjustment if adjustment > 0 else 0.0
    minimum = baseline - alpha * covariance
    if minimum < -1e-10 * max(1, baseline):
        raise ValueError("covariance violates variance bound")
    return dict(
        hindsight_scalar=float(alpha),
        minimum_empirical_ratio=float(max(0, minimum) / baseline) if baseline > 0 else None,
        estimator_selected=False,
        scope="one_scalar_on_observed_diagnostic_vectors_not_a_population_bound",
    )


def component_evidence(rows):
    """Describe all sampler slots; never select components or refit from outcomes."""
    if not rows or any(r["status"] != "complete" for r in rows):
        return dict(complete_denominator_analysis_available=False)
    slots, records = {}, []
    totals = {
        name: [aggregate(r, name) for r in rows] for name in ("training_terms", "diagnostic_terms")
    }
    for row in rows:
        for j, (mass, count) in enumerate(zip(row["mixture_masses"], row["allocation"]["counts"])):
            factor = mass**2 / count
            train = {k: float(factor * np.sum(v)) for k, v in row["training_terms"][j].items()}
            diagnostic = {
                k: float(factor * np.sum(v)) for k, v in row["diagnostic_terms"][j].items()
            }
            floor = np.asarray(row["training_floor"][j]["projection_residual_energy"], float)
            if not np.isfinite(floor).all() or np.any(floor < 0):
                raise ValueError("invalid empirical projection energy")
            record = dict(
                trial=row["trial"],
                component=j,
                component_sha256=row["component_fits"][j]["component_sha256"],
                proposal_mass=mass,
                allocated_nodes=count,
                training=train,
                diagnostic=diagnostic,
                projection_energy=float(factor * floor.sum()),
            )
            records.append(record)
            slot = slots.setdefault(
                str(j),
                dict(
                    constructions=0,
                    training={k: 0.0 for k in train},
                    diagnostic={k: 0.0 for k in diagnostic},
                    projection_energy=0.0,
                ),
            )
            slot["constructions"] += 1
            slot["projection_energy"] += record["projection_energy"]
            for name, values in (("training", train), ("diagnostic", diagnostic)):
                for k, v in values.items():
                    slot[name][k] += v
    for name, key in (("training", "training_terms"), ("diagnostic", "diagnostic_terms")):
        for term in totals[key][0]:
            expected = sum(float(t[term].sum()) for t in totals[key])
            observed = sum(s[name][term] for s in slots.values())
            if not np.isclose(observed, expected, rtol=1e-10, atol=1e-10):
                raise ValueError("component evidence does not reconcile")
    residual = sum(s["diagnostic"]["residual"] for s in slots.values())
    for slot in slots.values():
        b = slot["diagnostic"]["baseline"]
        t = slot["training"]["baseline"]
        slot["diagnostic_ratio"] = slot["diagnostic"]["residual"] / b if b > 0 else None
        slot["training_ratio"] = slot["training"]["residual"] / t if t > 0 else None
        slot["projection_ratio"] = slot["projection_energy"] / t if t > 0 else None
        slot["residual_share"] = slot["diagnostic"]["residual"] / residual if residual > 0 else None
    return dict(
        complete_denominator_analysis_available=True, component_slots=slots, records=records
    )


def analyze(store, digest):
    m, rows = read_result(store, digest)
    cases = {}
    for i, rs in rows.items():
        cases[i] = {**diagnose_rows(rs), "component_evidence": component_evidence(rs)}
        if cases[i]["complete_denominator_analysis_available"]:
            cases[i]["scalar_rescaling_diagnostic"] = scalar_rescaling_diagnostic(
                cases[i]["signed_total_terms"]
            )
    return dict(
        report_id=digest,
        decision=m["decision"],
        source_sha256=m["source_sha256"],
        summaries=m["summaries"],
        cases=cases,
        requested=sum(len(rs) for rs in rows.values()),
        target_evaluations=sum(
            r.get("work", {}).get("total", 0) for rs in rows.values() for r in rs
        ),
        stored_files=sum(1 for p in store.root.rglob("*") if p.is_file()),
        stored_bytes=sum(p.stat().st_size for p in store.root.rglob("*") if p.is_file()),
        numerical_certified=False,
        ranking_ready=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    result = analyze(EvidenceStore(args.store), args.digest)
    print(json.dumps({**result, "analysis_payload_sha256": sha256(json_bytes(result))}, indent=2))


if __name__ == "__main__":
    main()
