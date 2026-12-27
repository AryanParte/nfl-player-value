"""Benchmark-only perturbations on the consumed finite-model QB archive."""

from collections import Counter
from math import fsum, isclose

import numpy as np

from nfl_value.contrast_cohorts import make_cohorts
from nfl_value.multiseason_math import contrast
from scripts.chart_timing import cell_weights, qb_chart
from scripts.qb_support_study import BENCHMARKS


def same_weights(actual, expected):
    if any(
        not isclose(actual.get(p, 0), expected.get(p, 0), rel_tol=0, abs_tol=1e-12)
        for p in actual.keys() | expected.keys()
    ):
        raise ValueError("benchmark weights differ")


def verify(left, right):
    a, b = np.asarray(left), np.asarray(right)
    if (
        a.shape != b.shape
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or not np.allclose(a, b, rtol=0, atol=1e-8)
    ):
        raise ValueError("signed EP mismatch")


def movement(old, new):
    old, new = np.asarray(old), np.asarray(new)
    tied = (np.abs(old) <= 1e-8) | (np.abs(new) <= 1e-8)
    return {
        "targets": len(old),
        "ties_either": int(tied.sum()),
        "reversals": int(((np.sign(old) != np.sign(new)) & ~tied).sum()),
        "min_change_ep": float(np.min(new - old)),
        "max_change_ep": float(np.max(new - old)),
        "max_absolute_change_ep": float(np.max(abs(new - old))),
    }


def changes(counts, old, new, shift):
    counts = np.asarray(counts)
    old, new = np.asarray(old), np.asarray(new)
    verify(new - old, -counts * shift)
    i, j = np.triu_indices(len(counts), 1)
    before, after = old[i] - old[j], new[i] - new[j]
    verify(after - before, (counts[j] - counts[i]) * shift)
    equal = counts[i] == counts[j]
    verify(after[equal], before[equal])
    return {
        "benchmark_change_ep_per_dropback": shift,
        "signed": movement(old, new),
        "pairs": movement(before, after),
        "equal_workload_pairs": int(equal.sum()),
    }


def evaluate(ctx, evidence, games, cutoff, view, *, reference=False):
    """Keep the observed player support fixed. Never fill a missing coefficient."""

    def blocked(reasons):
        if reference:
            raise ValueError(f"reference incomplete: {reasons}")
        return {"complete": False, "blockers": dict(reasons)}

    chart = qb_chart(view)
    cohort = make_cohorts(ctx["current"], evidence, chart, games, cutoff=cutoff)
    if "QB" not in cohort["weights"]:
        return blocked(Counter(v["reason"] for v in cohort["audit"]["QB"]["blocked_reasons"]))
    weights = cohort["weights"]["QB"]
    prior = ctx["parent"]["season"]["benchmark_weights"]
    for key in BENCHMARKS:
        if reference or key != "first_unit":
            same_weights(weights[key], prior[key])

    cells = cell_weights(games)
    raw = Counter()
    for member in chart["assignments"]:
        raw[member["player_id"]] += cells[member["team_id"], member["game_id"]]
    same_weights(raw, weights["first_unit"])
    model = ctx["models"]["evolving"]
    names, beta = model["names"], np.asarray(model["coefficients"])
    if len(names) != len(set(names)) or beta.shape != (len(names),) or not np.isfinite(beta).all():
        raise ValueError("invalid coefficient vector")
    coefs = dict(zip(names, beta))
    ids = set(raw) | set(prior["first_unit"]) | set(prior["equal_player"])
    if any(f"{prefix}{p}" not in coefs for p in ids for prefix in ("qb/", "innovation/2026/")):
        return blocked({"missing_coefficient": 1})
    effect = {p: float(coefs[f"qb/{p}"] + coefs[f"innovation/2026/{p}"]) for p in ids}

    def expectation(roster):
        return fsum(effect[p] * w for p, w in roster.items() if w)

    primary = expectation(raw)
    shift = primary - expectation(prior["first_unit"])
    values = ctx["values"]
    counts = [v["opportunities"] for v in values]
    for key in BENCHMARKS:
        positive = {k: w for k, w in weights[key].items() if w}
        center = expectation(positive)
        observed, evaluated = [], []
        for player in values:
            p, n = player["player_id"], player["opportunities"]
            row = contrast(names, p, n, positive, season=2026)
            total = float(row @ beta)
            ledger = fsum(g["opportunities"] * (effect[p] - center) for g in player["game_ledger"])
            verify(total, ledger)
            observed.append(player["benchmarks"][key]["expected_points"])
            evaluated.append(total)
        if reference or key != "first_unit":
            verify(observed, evaluated)
        if key == "first_unit":
            first = changes(counts, observed, evaluated, shift)
    return {
        "complete": True,
        "first_unit_members": len(raw),
        "without_observed_dropbacks": len(raw.keys() - prior["equal_player"].keys()),
        "weight_total_variation": fsum(abs(raw[p] - prior["first_unit"].get(p, 0)) for p in ids)
        / 2,
        **first,
    }
