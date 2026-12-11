"""Describe approximation capacity and independent residuals without selecting a repair."""

import argparse
from collections import Counter
import json
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.amortized_study import aggregate, read_result


def divide(numerator, denominator):
    return float(numerator / denominator) if denominator > 0 else None


def coordinate(index, n=8, blocks=3):
    stride = 1 + 3 * n
    if index >= stride * blocks:
        return dict(
            prior=(index - stride * blocks) // n,
            quantity="wrong_endpoint",
            contrast=(index - stride * blocks) % n,
        )
    prior, within = divmod(index, stride)
    if within == 0:
        return dict(prior=prior, quantity="mass", contrast=None)
    group, contrast = divmod(within - 1, n)
    return dict(prior=prior, quantity=("mean", "lower_cdf", "upper_cdf")[group], contrast=contrast)


def diagnose_rows(rows):
    counts = Counter(r["status"] for r in rows)
    result = dict(
        status_counts=dict(counts),
        failures=dict(
            Counter(
                f"{r.get('failed_stage', r['status'])}: {r.get('error', '')}"
                for r in rows
                if r["status"] != "complete"
            )
        ),
    )
    if not rows or counts["complete"] != len(rows):
        return {**result, "complete_denominator_analysis_available": False}
    train = [aggregate(r, "training_terms") for r in rows]
    diagnostic = [aggregate(r, "diagnostic_terms") for r in rows]
    combined = {
        name: {k: sum(r[k] for r in values) for k in values[0]}
        for name, values in (("training", train), ("diagnostic", diagnostic))
    }
    floor = sum(
        np.sum(
            np.array([c["projection_residual_energy"] for c in r["training_floor"]])
            * (np.square(r["mixture_masses"]) / r["allocation"]["counts"])[:, None],
            axis=0,
        )
        for r in rows
    )
    t, d = combined["training"], combined["diagnostic"]
    worst = int(np.argmax(d["residual"]))
    groups = {}
    for k in range(len(floor)):
        label = coordinate(k)
        key = f"{label['prior']}/{label['quantity']}"
        groups.setdefault(key, []).append(k)
    grouped = {
        key: dict(
            coordinates=indices,
            training_ratio=divide(t["residual"][indices].sum(), t["baseline"][indices].sum()),
            training_floor_ratio=divide(floor[indices].sum(), t["baseline"][indices].sum()),
            diagnostic_ratio=divide(d["residual"][indices].sum(), d["baseline"][indices].sum()),
        )
        for key, indices in groups.items()
    }
    return {
        **result,
        "complete_denominator_analysis_available": True,
        "training_residual_ratio": divide(t["residual"].sum(), t["baseline"].sum()),
        "training_projection_floor_ratio": divide(floor.sum(), t["baseline"].sum()),
        "diagnostic_residual_ratio": divide(d["residual"].sum(), d["baseline"].sum()),
        "coordinates_worsened": int(np.sum(d["residual"] > d["baseline"])),
        "coordinate_count": len(d["residual"]),
        "worst_residual_coordinate": dict(
            index=worst,
            **coordinate(worst),
            signed_terms={k: float(v[worst]) for k, v in d.items()},
            variance_ratio=divide(d["residual"][worst], d["baseline"][worst]),
        ),
        "signed_total_terms": {k: float(v.sum()) for k, v in d.items()},
        "prior_functional_groups": grouped,
        "coordinate_diagnostics": [
            dict(
                index=k,
                **coordinate(k),
                training_ratio=divide(t["residual"][k], t["baseline"][k]),
                training_floor_ratio=divide(floor[k], t["baseline"][k]),
                diagnostic_ratio=divide(d["residual"][k], d["baseline"][k]),
            )
            for k in range(len(floor))
        ],
    }


def analyze(store, digest):
    m, rows = read_result(store, digest)
    return dict(
        report_id=digest,
        decision=m["decision"],
        source_sha256=m["source_sha256"],
        summaries=m["summaries"],
        cases={i: diagnose_rows(rs) for i, rs in rows.items()},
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
