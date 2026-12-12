"""Describe transport failures without selecting new maps or discarding coordinates."""

import argparse
from collections import Counter
import json
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.analyze_amortized_controls import coordinate, divide
from scripts.transport_study import energy, read_result


def diagnose(rows):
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
    totals = {
        arm: {
            key: sum(energy(r["arms"][arm])[key] for r in rows)
            for key in ("baseline", "adjustment", "minus_twice_covariance", "residual")
        }
        for arm in ("baseline", "candidate")
    }
    b, c = totals["baseline"], totals["candidate"]
    if len(b["residual"]) != 99 or len(c["residual"]) != 99:
        raise ValueError("complete 99-coordinate diagnostic required")
    groups = {}
    for k in range(99):
        label = coordinate(k)
        groups.setdefault(f"{label['prior']}/{label['quantity']}", []).append(k)

    def terms(values, indices):
        return {key: float(v[indices].sum()) for key, v in values.items()}

    grouped = {}
    for label, indices in groups.items():
        bs, cs = terms(b, indices), terms(c, indices)
        grouped[label] = dict(
            indices=indices,
            candidate_vs_baseline=divide(cs["residual"], bs["residual"]),
            baseline_control_ratio=divide(bs["residual"], bs["baseline"]),
            candidate_control_ratio=divide(cs["residual"], cs["baseline"]),
            signed_arm_terms=dict(baseline=bs, candidate=cs),
        )
    component_records = []
    for r in rows:
        for name, arm in r["arms"].items():
            weighted = []
            for j, (mass, count, component) in enumerate(
                zip(arm["mixture_masses"], arm["allocation"]["counts"], arm["diagnostic"]["terms"])
            ):
                scaled = {key: float(mass**2 / count * np.sum(v)) for key, v in component.items()}
                weighted.append(scaled)
                component_records.append(
                    dict(
                        trial=r["trial"],
                        arm=name,
                        component=j,
                        mass=mass,
                        allocated_count=count,
                        signed_terms=scaled,
                    )
                )
            expected = energy(arm)
            for key in expected:
                if not np.isclose(
                    sum(v[key] for v in weighted), expected[key].sum(), rtol=1e-10, atol=1e-10
                ):
                    raise ValueError("component and full-family energy differ")
    return {
        **result,
        "complete_denominator_analysis_available": True,
        "coordinates_worsened": int(np.sum(c["residual"] > b["residual"])),
        "signed_arm_totals": {name: terms(values, slice(None)) for name, values in totals.items()},
        "prior_functional_groups": grouped,
        "fitting_ess_range": [
            min(r["map"]["effective_sample_size"] for r in rows),
            max(r["map"]["effective_sample_size"] for r in rows),
        ],
        "maximum_training_weight": max(r["map"]["maximum_weight"] for r in rows),
        "residual_scale_ranges": np.column_stack(
            [
                np.min([r["map"]["state"]["residual_scale"] for r in rows], axis=0),
                np.max([r["map"]["state"]["residual_scale"] for r in rows], axis=0),
            ]
        ).tolist(),
        "maximum_round_trip_absolute_error": max(
            r["round_trip_maximum_absolute_error"] for r in rows
        ),
        "component_records": component_records,
    }


def analyze(store, digest):
    m, rows = read_result(store, digest)
    return dict(
        report_id=digest,
        decision=m["decision"],
        source_sha256=m["source_sha256"],
        summaries=m["summaries"],
        cases={i: diagnose(rs) for i, rs in rows.items()},
        requested=sum(map(len, rows.values())),
        target_evaluations=sum(
            r.get("work", {}).get("total", 0) for rs in rows.values() for r in rs
        ),
        stored_files=sum(p.is_file() for p in store.root.rglob("*")),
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
