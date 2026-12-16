"""Recompute the signed loss and every interval failure from saved paired draws."""

import argparse
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.component_allocation import weighted_total, pilot_allocation
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import analyze_training_selection as previous
from scripts import within_stratum_study as study

SPLITS = ("training", "holdout", "scrambles")


def loss_breakdown(records, columns):
    """Pool within-fit variances. Never pool responses across fitted proposals."""
    result = {}
    for part in SPLITS:
        a, b, adjustment, cross = [
            np.asarray([r[part][field] for r in records])[:, columns]
            for field in ("pooled", "within", "adjustment", "minus_twice_covariance")
        ]
        if not np.isfinite([a, b, adjustment, cross]).all() or not np.allclose(
            b, a + adjustment + cross, atol=1e-11, rtol=1e-10
        ):
            raise ValueError("signed variance difference does not reconcile")
        base = float(a.sum())
        result[part] = dict(
            ratio=float(b.sum() / base) if base else None,
            removed_variance_over_base=float(adjustment.sum() / base) if base else None,
            minus_twice_covariance_over_base=float(cross.sum() / base) if base else None,
            improved=int(np.sum(b.sum(axis=1) < a.sum(axis=1))),
        )
    return result


def verify_trial(row, p, masses):
    weights = row["mixture_masses"]
    pilot = pilot_allocation(row["pilot_plain"], row["pilot_controlled"], weights, p)
    if json_bytes(pilot) != json_bytes(row["allocation"]):
        raise ValueError("allocation differs from the retained pilot")
    if row["calls"] != sum(row["charges"].values()) or row["calls"] != row["standalone"] + 8192:
        raise ValueError("target charges do not reconcile")
    correction = weighted_total(row["correction"], weights)
    transform = study.parent.ratio_transform(row["reference"], 8, 3)
    coarse = [weighted_total(row["coarse"][k], weights) for k in study.ARMS]
    measured = study.paired_terms(*(v @ transform for v in coarse))
    if json_bytes(measured) != json_bytes(row["scrambles"]):
        raise ValueError("coarse variance differs from saved components")
    issues = {}
    for arm, base in zip(study.ARMS, coarse, strict=True):
        assessment = row["assessment"][arm]
        diagnosis = previous.decompose(base, correction, assessment, masses)
        failed = diagnosis["failures"]
        missed = np.flatnonzero(~np.array(assessment["covered"], bool)).tolist()
        if failed or missed:
            previous.split_coarse(
                {"coarse": row["coarse"][arm]}, weights, base, correction, diagnosis
            )
            issues[arm] = dict(precision=failed, missed=missed)
    return issues


def analyze(store, digest):
    settings, plan, p, family = study.plans()
    manifest = json.loads(store.read(digest, manifest=True))
    keys = {f"{i}/{j}" for i in settings["targets"] for j in range(settings["trials"])}
    if (
        manifest["settings"] != settings
        or set(manifest["objects"]) != keys
        or manifest["hashes"] != study.HASHES
        or manifest["source_sha256"] != sha256(Path(study.__file__).read_bytes())
        or manifest["parent_plan_sha256"] != study.parent.PLAN_HASH
    ):
        raise ValueError("design, producer or complete inventory differs")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in manifest["objects"].values()} | {("manifests", digest)}
    )
    summaries, comparisons, issues = {}, {}, {}
    upper = study.parent.family_study.expected_family(8, family["masses"])[-1]
    calls = peak = standalone = 0
    for case_id, spec in settings["targets"].items():
        records = []
        for j in range(settings["trials"]):
            key = f"{case_id}/{j}"
            r = study.parent.storage.decode(store, manifest["objects"][key])
            if (r["target"], r["trial"]) != (int(case_id), j):
                raise ValueError("trial identity mismatch")
            calls += r["calls"]
            peak = max(peak, r["calls"])
            standalone = max(standalone, r.get("standalone", 0))
            records.append({k: r[k] for k in ("trial", "status", "assessment", *SPLITS) if k in r})
            if r["status"] != "complete":
                issues[key] = dict(status=r["status"], error=r["error"])
                continue
            problems = verify_trial(r, p, family["masses"])
            if problems:
                issues[key] = problems
        summary = study.summarize(records, spec["kind"], settings, plan)
        summaries[case_id] = summary
        if summary["completed"] == settings["trials"]:
            comparisons[case_id] = dict(
                all=loss_breakdown(records, slice(None)), upper=loss_breakdown(records, upper)
            )
    passed = all(r["passed"] for r in summaries.values())
    decision = "eligible_for_powered_design" if passed else "reject"
    if (
        summaries != manifest["summaries"]
        or decision != manifest["decision"]
        or calls != manifest["calls"]
        or set(manifest["references"]) != set(settings["targets"])
    ):
        raise ValueError("decision or study evidence differs")
    return dict(
        report_id=digest,
        producer=manifest["revision"],
        decision=decision,
        maximum_truth_error=max(x["maximum_error"] for x in manifest["references"].values()),
        calls=calls,
        maximum_standalone=standalone,
        maximum_study=peak,
        summaries=summaries,
        comparisons=comparisons,
        issues=issues,
        numerical_certified=False,
        ranking_ready=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    report = analyze(EvidenceStore(args.store, compare=True), args.digest)
    print(json_bytes(report).decode(), end="")


if __name__ == "__main__":
    main()
