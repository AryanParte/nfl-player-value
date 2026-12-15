"""Attribute selection reversals and reconstruct precision from retained components."""

import argparse
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import analyze_training_selection as previous, paired_selection_study as study


def ratios(blocks):
    return [
        b / p if p else None for p, b in zip(blocks["baseline"], blocks["candidate"], strict=True)
    ]


def compare(losses, holdout):
    """Compare total proxy ordering and prior dominance without changing the choice."""
    train = study.paired.choose(losses)
    check = study.paired.choose(holdout)
    winner = train["selected"]
    terms = []
    for arm in study.paired.ARMS:
        before, after = (np.asarray(x[arm], float).sum(axis=1) for x in (losses, holdout))
        for j, (a, b) in enumerate(zip(before, after, strict=True)):
            terms.append(
                dict(arm=arm, slot=j, training=float(a), holdout=float(b), change=float(b - a))
            )
    totals = {k: sum(v) for k, v in check["prior_losses"].items()}
    return dict(
        selected=winner,
        training_ratios=ratios(train["prior_losses"]),
        holdout_ratios=ratios(check["prior_losses"]),
        lost_dominance=train["selected"] != check["selected"],
        excess_total=totals[winner] - min(totals.values()),
        largest_movement=max(terms, key=lambda t: abs(t["change"])),
    )


def held_out_weights(arm, p):
    """Compare m²/n-weighted losses even when two slots had one training draw."""
    masses = arm["mixture_masses"]
    counts = arm["allocation"]["counts"]
    terms = arm["diagnostic"]["terms"]
    expected = study.parent.rule.losses(
        arm, budget=p["nodes_per_replicate"], minimum=p["allocation_minimum_nodes"]
    )
    v = np.stack(
        [
            m * m / n * np.asarray(t["residual"])
            for m, n, t in zip(masses, counts, terms, strict=True)
        ]
    )
    own = np.array(
        [v[:, 25 * j : 25 * (j + 1)].sum() + v[:, 75 + 8 * j : 83 + 8 * j].sum() for j in range(3)]
    )
    if not np.allclose(own, expected, atol=1e-13, rtol=1e-12):
        raise ValueError("prior totals differ")
    return v


def precision_summary(rows):
    result = previous.diagnosis(rows)
    # Summing numpy.bool_ threshold crossings returns an int64 on non-empty failures.
    for key in ("point_alone_exceeds", "allowance_alone_exceeds"):
        result[key] = int(result[key])
    return result


def analyze(store, digest):
    settings, _, plan = study.plans()
    m = study.read(store, digest, settings, plan)
    family = json.loads(Path(settings["family_plan"]).read_bytes())
    rules = study.parent.family_study.require_plan(family)
    p = study.parent.fit.execution_plan(plan, rules, 8)
    rows = []
    for i in settings["targets"]:
        for j in range(settings["trials"]):
            r = study.parent.storage.decode(store, m["objects"][f"{i}/{j}"])
            item = study.parent.sketch(r)
            rows.append(item)
            if r["status"] != "complete":
                continue
            holdout = {k: held_out_weights(v, p) for k, v in r["holdout"].items()}
            item["comparison"] = compare(r["selection"]["weighted"], holdout)
            chosen = r["choice"]["selected"]
            entropy = [settings["base_seed"], 3, i, j]
            coarse, correction = study.parent.reconstruct(
                r["integration"], r["training"], chosen, entropy, p
            )
            reasons = previous.decompose(
                coarse, correction, r["assessment"], family["family"]["masses"]
            )
            weights = r["training"]["arms"][chosen]["mixture_masses"]
            previous.split_coarse(r["integration"], weights, coarse, correction, reasons)
            item["diagnosis"] = reasons
            item["missed"] = np.flatnonzero(~np.array(r["assessment"]["covered"], bool)).tolist()
    complete = [r for r in rows if r["status"] == "complete"]
    errors = {
        f"{r['target']}/{r['trial']}": r["comparison"]
        for r in complete
        if r["comparison"]["excess_total"] > 0 or r["comparison"]["lost_dominance"]
    }
    for i in settings["targets"]:
        totals = m["summaries"][str(i)]
        if "worse_choices" in totals and totals["worse_choices"] != sum(
            r["comparison"]["excess_total"] > 0 for r in complete if r["target"] == i
        ):
            raise ValueError("held-out reversal count disagrees with decision")
    return dict(
        report_id=digest,
        producer=m["revision"],
        source_sha256=m["source_sha256"],
        diagnostic_sha256=sha256(Path(__file__).read_bytes()),
        plan_sha256=m["plan_sha256"],
        analysis_rows_sha256=sha256(json_bytes(rows)),
        calls=m["calls"],
        decision=m["decision"],
        summaries=m["summaries"],
        precision=precision_summary(rows),
        reversals=errors,
        maximum_truth_error=max(v["maximum_error"] for v in m["references"].values()),
        coverage_misses={
            f"{r['target']}/{r['trial']}": r["missed"] for r in complete if r["missed"]
        },
        precision_failures={
            f"{r['target']}/{r['trial']}": r["diagnosis"]["failures"]
            for r in complete
            if r["diagnosis"]["failures"]
        },
        numerical_certified=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    result = analyze(EvidenceStore(args.store), args.digest)
    print(json.dumps(result, indent=2, allow_nan=False))
