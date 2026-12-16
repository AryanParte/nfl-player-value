"""Post-study comparison of proxy ranks and actual coarse variance, offline only."""

import argparse
import json
from pathlib import Path
import socket

import numpy as np
from scipy.stats import rankdata

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import analyze_paired_selection as analysis, paired_selection_study as study


def ranks(proxy, observed):
    if (
        proxy.ndim != 1
        or proxy.shape != observed.shape
        or len(proxy) < 2
        or not np.isfinite([proxy, observed]).all()
        or min(proxy.min(), observed.min()) < 0
    ):
        raise ValueError("matched nonnegative variances required")
    a, b = rankdata(-proxy), rankdata(-observed)
    rho = float(np.corrcoef(a, b)[0, 1]) if np.ptp(a) and np.ptp(b) else None
    return a, b, dict(spearman=rho, largest_proxy_rank=float(max(a[b == b.min()])))


def tail(coarse, correction, position):
    m, k = position["denominator"], position["coordinate"]
    if position["quantity"] not in ("lower_cdf", "upper_cdf"):
        raise ValueError("a probability coordinate is required")
    total = coarse + correction
    normalizer = total[:, m].mean()
    mass = coarse[:, m]
    small = coarse[:, k]
    s = total[:, k].mean() / normalizer
    if position["quantity"] == "upper_cdf":
        small = mass - small
        s = 1 - s
    covariance = np.cov(small, s * mass, ddof=1) / len(mass) / (normalizer * 0.001) ** 2
    terms = dict(
        tail=float(covariance[0, 0]),
        mass=float(covariance[1, 1]),
        minus_twice_covariance=float(-2 * covariance[0, 1]),
    )
    if not np.isclose(
        sum(terms.values()), position["scaled_variance"]["coarse"], rtol=1e-10, atol=1e-13
    ):
        raise ValueError("tail and original coarse variance disagree")
    return terms


def review(store, digest):
    settings, _, plan = study.plans()
    m = study.read(store, digest, settings, plan)
    family = json.loads(Path(settings["family_plan"]).read_bytes())
    p = study.parent.fit.execution_plan(plan, study.parent.family_study.require_plan(family), 8)
    masses = family["family"]["masses"]
    cols = study.parent.family_study.expected_family(8, masses)[3]
    rows, failed = {}, {}
    for key, entry in m["objects"].items():
        r = study.parent.storage.decode(store, entry)
        if r["status"] != "complete":
            continue
        winner = r["choice"]["selected"]
        train = r["training"]
        entropy = [settings["base_seed"], 3, r["target"], r["trial"]]
        coarse, correction = study.parent.reconstruct(r["integration"], train, winner, entropy, p)
        d = study.parent.ratio_transform(train["training_reference"], 8, 3)
        measured = np.var(coarse @ d[:, cols], axis=0, ddof=1) / len(coarse)
        proxy = analysis.held_out_weights(r["holdout"][winner], p).sum(axis=0)[cols]
        a, b, rows[key] = ranks(proxy, measured)
        diagnosis = analysis.previous.decompose(coarse, correction, r["assessment"], masses)
        for pos in diagnosis["failures"]:
            if pos["quantity"] == "mean_sd":
                continue
            j = cols.index(pos["coordinate"])
            failed[f"{key}/{cols[j]}"] = dict(
                proxy_rank=float(a[j]),
                measured_rank=float(b[j]),
                terms=tail(coarse, correction, pos),
            )
    summary = {}
    for case in settings["targets"]:
        group = [v for k, v in rows.items() if k.startswith(f"{case}/")]
        corr = [r["spearman"] for r in group if r["spearman"] is not None]
        summary[str(case)] = dict(
            fits=len(group),
            constant=len(group) - len(corr),
            median_spearman=float(np.median(corr)) if corr else None,
            largest_proxy_ranks=[r["largest_proxy_rank"] for r in group],
        )
    return dict(
        report_id=digest,
        source_sha256=sha256(Path(__file__).read_bytes()),
        ranks_sha256=sha256(json_bytes(rows)),
        cases=summary,
        failures=failed,
        independent_trials_added=0,
        scope="posthoc_only",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json.dumps(review(EvidenceStore(args.store), args.digest), indent=2, allow_nan=False))
