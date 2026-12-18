"""Invert ratio tests at the known truth on the completed December 18 study."""

import argparse
from collections import Counter
import json
import socket

import numpy as np
from scipy.stats import beta, t

from nfl_value.component_allocation import weighted_total
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import analyze_independent_training as analysis
from scripts.analyze_gradient_study import label
from scripts.independent_training import parent, quantities

REPORT = "5f4f5ed6cea0515036f45126782d1102ab6595d3676bf4c55f6f10749c6b38f2"


def invert(coarse, correction, masses, assessment):
    expected, denominators, _, _, _ = parent.family_study.expected_family(8, masses)
    base, fine = np.asarray(coarse, float), np.asarray(correction, float)
    if base.shape != (64, 99) or base.shape != fine.shape or not np.isfinite([base, fine]).all():
        raise ValueError("complete paired scrambles required")
    width = len(expected)
    denominator = np.asarray(denominators)
    ratios = denominator >= 0

    def residual(values, constant):
        z = values[:, :width].copy()
        z[:, ratios] -= values[:, denominator[ratios]] * expected[ratios]
        z[:, ~ratios] -= constant * expected[~ratios]
        return z

    a, b = residual(base, 1), residual(fine, 0)
    z = a + b
    n = len(z)
    mean = z.mean(axis=0)
    dev = z - mean
    ss = (dev**2).sum(axis=0)
    se = np.sqrt(ss / (n * (n - 1)))
    joint = float(t.isf(0.05 / (2 * width), n - 1))
    covered = np.abs(mean) <= joint * se
    marginal = np.abs(mean) <= t.isf(0.025, n - 1) * se
    if (
        assessment["simultaneous_critical"] != joint
        or assessment["covered"] != covered.tolist()
        or assessment["simultaneous_covered"] != bool(covered.all())
        or assessment["marginal_covered"] != marginal.tolist()
    ):
        raise ValueError("raw truth inversion disagrees with saved coverage")
    total = base + fine
    point = total.mean(axis=0)[:width]
    point[ratios] /= total.mean(axis=0)[denominator[ratios]]
    misses = []
    for k in np.flatnonzero(~covered).tolist():
        prior, kind, contrast = label(k)
        left = a[:, k] - a[:, k].mean()
        right = b[:, k] - b[:, k].mean()
        shares = None
        if ss[k] > 0:
            terms = np.array([left @ left, right @ right, 2 * (left @ right)]) / ss[k]
            if not np.isclose(terms.sum(), 1, atol=1e-10, rtol=1e-10):
                raise ValueError("truth variance does not reconcile")
            shares = dict(
                zip(("coarse", "correction", "twice_covariance"), terms.tolist(), strict=True)
            )
        misses.append(
            dict(
                coordinate=k,
                prior=prior,
                kind=kind,
                contrast=contrast,
                point_error=float(point[k] - expected[k]),
                statistic=float(mean[k] / se[k]) if se[k] else None,
                zero_error_bar=bool(se[k] == 0),
                shares=shares,
                largest_share=float(np.max(dev[:, k] ** 2) / ss[k]) if ss[k] else None,
            )
        )
    return dict(critical=joint, misses=misses, marginal_misses=np.flatnonzero(~marginal).tolist())


def review(store):
    checked = analysis.analyze(store, REPORT)
    if checked["issues"]:
        raise ValueError("requires the completed experiment")
    m = json.loads(store.read(REPORT, manifest=True))
    family = analysis.study.plans()[3]
    results = {}
    critical = set()
    for i, summary in checked["summaries"].items():
        rows = {arm: {} for arm in analysis.ARMS}
        for j in range(summary["completed"]):
            key = f"{i}/{j}"
            row = analysis.study.storage.decode(store, m["objects"][key])
            masses = row["mixture_masses"]
            correction = weighted_total(row["correction"], masses)
            physical, _, gradients = quantities(row["coarse"])
            for arm, values in zip(analysis.ARMS, (physical, gradients.mean(axis=0)), strict=True):
                rows[arm][key] = invert(
                    weighted_total(values, masses),
                    correction,
                    family["masses"],
                    row["assessment"][arm],
                )
        results[i] = {}
        for arm, trials in rows.items():
            misses = {k: v["misses"] for k, v in trials.items() if v["misses"]}
            hits = len(trials) - len(misses)
            if hits != summary[arm]["covered"]:
                raise ValueError("family coverage count differs")
            critical.update(v["critical"] for v in trials.values())
            marginal = Counter(k for v in trials.values() for k in v["marginal_misses"])
            results[i][arm] = dict(
                hits=hits,
                lower=float(beta.ppf(0.05, hits, len(trials) - hits + 1)) if hits else 0.0,
                missed_by_trial=misses,
                distinct=len({v["coordinate"] for group in misses.values() for v in group}),
                marginal_miss_counts={str(k): v for k, v in marginal.items()},
            )
    (joint,) = critical
    return dict(
        report_id=REPORT,
        cases=results,
        critical=joint,
        numerical_certified=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(review(EvidenceStore(args.store, compare=True))).decode(), end="")
