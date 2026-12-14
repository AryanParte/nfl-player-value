"""Recompute precision and decompose errors without altering the selected estimator."""

import argparse
from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.two_level_reference import combine
from scripts.analyze_family_controls import precision_reasons
from scripts.diagnose_archived_variance import ratio_variance_parts
from scripts import family_study, training_selection_study as study


def decompose(coarse, correction, assessment, masses):
    """Signed delta-method variance on failed coordinates, in tolerance units."""
    recomputed = family_study.assess(combine(coarse, correction), 8, masses)
    if json_bytes(recomputed) != json_bytes(assessment):
        raise ValueError("raw estimates and numerical confidence sets do not agree")
    reasons = precision_reasons(recomputed, 8, masses)
    failures = reasons.pop("failed_coordinates")
    expected, _, _, _, _ = family_study.expected_family(8, masses)
    bounds = recomputed["bounds"]
    evidence = []
    for pos in failures:
        k = pos["coordinate"]
        point = bounds["estimate"][k]
        allowance = max(abs(point - bounds["low"][k]), abs(bounds["high"][k] - point))
        tolerance = 0.01 if pos["quantity"] == "mean_sd" else 0.001
        parts = ratio_variance_parts(coarse, correction, pos["denominator"], k)
        evidence.append(
            dict(
                **pos,
                point_error=abs(point - expected[k]) / tolerance,
                allowance=allowance / tolerance,
                scaled_variance={
                    key: v / tolerance**2 for key, v in parts["variance_terms"].items()
                },
            )
        )
    return dict(**reasons, failures=evidence)


def split_coarse(record, masses, coarse, correction, reasons):
    """Split coarse variance by covariance with its total, preserving cross terms."""
    draws = np.asarray(record["coarse"], float)
    weights = np.asarray(masses, float)
    if (
        len(weights) not in (8, 10)
        or draws.shape != (len(coarse), len(weights), 99)
        or not np.allclose(np.einsum("ijk,j->ik", draws, weights), coarse, atol=1e-13, rtol=1e-12)
    ):
        raise ValueError("coarse strata do not reconstruct the selected representation")
    center = (coarse + correction).mean(axis=0)
    for f in reasons["failures"]:
        k, d = f["coordinate"], f["denominator"]
        scale = 0.01 if f["quantity"] == "mean_sd" else 0.001
        z = (
            (draws[:, :, k] - center[k] / center[d] * draws[:, :, d])
            * weights
            / (center[d] * scale)
        )
        z -= z.mean(axis=0)
        values = z.T @ z.sum(axis=1) / (len(z) * (len(z) - 1))
        if not np.isclose(values.sum(), f["scaled_variance"]["coarse"], rtol=1e-10, atol=1e-13):
            raise ValueError("signed coarse covariance does not reconcile")
        f["coarse_by_stratum"] = values.tolist()


def diagnosis(rows):
    complete = [r for r in rows if "diagnosis" in r]
    failed = [f for r in complete for f in r["diagnosis"]["failures"]]
    terms = {
        k: sum(f["scaled_variance"][k] for f in failed)
        for k in ("coarse", "correction", "twice_covariance")
    }
    variance = sum(terms.values())
    partitions = Counter()
    for r in complete:
        for f in r["diagnosis"]["failures"]:
            values = f["coarse_by_stratum"]
            if r["selected"] == "baseline":
                partitions["physical_only"] += sum(values)
            else:
                partitions["blend_physical"] += sum(values[:8])
                partitions["blend_mapped"] += sum(values[8:])
    return dict(
        requested=len(rows),
        analyzed=len(complete),
        point_failures=sum(r["diagnosis"]["any_point_outside"] for r in complete),
        wholly_outside=sum(r["diagnosis"]["any_interval_wholly_outside"] for r in complete),
        failed_coordinates=len(failed),
        failures_by_quantity=dict(Counter(f["quantity"] for f in failed)),
        failures_by_prior=dict(Counter(str(f["prior_block"]) for f in failed)),
        allowance_alone_exceeds=sum(f["allowance"] > 1 for f in failed),
        point_alone_exceeds=sum(f["point_error"] > 1 for f in failed),
        maximum_discrepancy=max((r["maximum_tolerance_ratio"] for r in complete), default=None),
        coarse_partition=dict(partitions),
        variance_terms=terms,
        variance_shares={k: v / variance if variance > 0 else None for k, v in terms.items()},
        failures=[
            dict(trial=r["trial"], error=r.get("error")) for r in rows if r["status"] != "complete"
        ],
    )


def analyze(store, digest):
    settings, _, plan = study.plans()
    m = study.read_manifest(store, digest, settings)
    family = json.loads(Path(settings["family_plan"]).read_bytes())
    parent = family_study.require_plan(family)
    p = study.fit.execution_plan(plan, parent, 8)
    masses = family["family"]["masses"]
    rows = []
    for i in settings["targets"]:
        for j in range(settings["trials"]):
            r = study.storage.decode(store, m["objects"][f"{i}/{j}"])
            if (r["target"], r["trial"]) != (i, j):
                raise ValueError("record identity differs")
            item = study.sketch(r)
            if r["status"] == "complete":
                training = r["training"]
                choice = study.rule.choose(
                    training["arms"],
                    budget=p["nodes_per_replicate"],
                    minimum=p["allocation_minimum_nodes"],
                )
                if choice != r["choice"]:
                    raise ValueError("selection differs from training-only decision")
                coarse, correction = study.reconstruct(
                    r["integration"],
                    training,
                    choice["selected"],
                    [settings["base_seed"], 3, i, j],
                    p,
                )
                item["diagnosis"] = decompose(coarse, correction, r["assessment"], masses)
                split_coarse(
                    r["integration"],
                    training["arms"][choice["selected"]]["mixture_masses"],
                    coarse,
                    correction,
                    item["diagnosis"],
                )
            rows.append(item)
    if json_bytes(
        study.manifest(settings, plan, m["revision"], m["references"], m["objects"], rows)
    ) != json_bytes(m):
        raise ValueError("complete saved decision does not reproduce")
    return dict(
        report_id=digest,
        decision=m["decision"],
        producer=m["revision"],
        source_sha256=m["source_sha256"],
        diagnostic_sources={
            p: sha256(Path(p).read_bytes())
            for p in (
                "scripts/analyze_training_selection.py",
                "scripts/analyze_family_controls.py",
                "scripts/diagnose_archived_variance.py",
            )
        },
        summaries=m["summaries"],
        calls=m["calls"],
        independent_trials_added=0,
        maximum_truth_check_error=max(v["maximum_error"] for v in m["references"].values()),
        cases={
            str(i): diagnosis([r for r in rows if r["target"] == i]) for i in settings["targets"]
        },
        rows=rows,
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
    print(
        json.dumps(
            {**result, "payload_sha256": sha256(json_bytes(result))}, indent=2, allow_nan=False
        )
    )


if __name__ == "__main__":
    main()
