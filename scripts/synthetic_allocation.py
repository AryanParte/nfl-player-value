"""End-to-end continuous allocation control. Only fixed synthetic EP outcomes."""

from math import factorial, log, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.linalg import null_space
from scipy.special import gammaln, roots_legendre

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.variance_mixture import cell, response_stats, system
from scripts.continuous_allocation import AllocationBasis
from scripts.qb_allocation import check
from scripts.qb_allocation_study import pinned
from scripts.qb_support_study import BENCHMARKS


SCORES = (
    (-1, 0.25, 0.75, 2),
    (-0.75, 0, 0.5, -0.5, 0.25, 1),
    (-1.75, 0.25, -0.5, 1, -0.75, -0.25, -1, 0.5),
)
COUNTS = np.array([len(row) for row in SCORES])
GAMES = np.repeat(COUNTS[:, None] // 2, 2, axis=1)
WEIGHTS = np.array([[1, 2, 2, 1], [1, 1, 1, 0], [4, 6, 8, 0]], dtype=float)
WEIGHTS /= WEIGHTS.sum(axis=1, keepdims=True)
PLAYERS = np.vstack([COUNTS[:, None] * (np.eye(4)[:3] - w) for w in WEIGHTS])
LEFT, RIGHT = (np.concatenate([a + 3 * j for j in range(3)]) for a in np.triu_indices(3, 1))
LOADINGS = np.vstack([PLAYERS, PLAYERS[LEFT] - PLAYERS[RIGHT]])
SHAPE = 3 + (COUNTS.sum() - 1) / 2
BASIS = AllocationBasis.build(np.eye(4) / 2, [1, 1, 1, 0], LOADINGS)
Z = np.repeat(np.eye(3), COUNTS, axis=0)


def grouped(y, q, o):
    """Integrate the flat intercept explicitly with three group averages."""
    d = 2 * np.exp(-q) + np.exp(-o)
    weights = COUNTS[:, None] / (1 + COUNTS[:, None] * d)
    averages = (Z.T @ y) / COUNTS
    within = np.sum((y - Z @ averages) ** 2)
    intercept = (averages @ weights) / weights.sum(axis=0)
    errors = averages[:, None] - intercept
    b = 4.5 + 0.5 * (within + np.sum(weights * errors**2, axis=0))
    logdet = np.log1p(COUNTS[:, None] * d).sum(axis=0) + np.log(weights.sum(axis=0))
    return -0.5 * logdet - SHAPE * np.log(b), b, 2 * np.exp(-q) * weights * errors


def projected(y, q, o):
    """Restricted likelihood via contrasts in the original play space."""
    centered = Z - Z.mean(axis=0)
    u, s, vh = np.linalg.svd(centered, full_matrices=False)
    if s[1] < 1e-10 or s[2] > 1e-10:
        raise ValueError("unexpected synthetic projection rank")
    u, s, vh = u[:, :2], s[:2], vh[:2]
    response = y - y.mean()
    coeff = u.T @ response
    outside = np.sum((response - u @ coeff) ** 2)
    eigen = 1 + s[:, None] ** 2 * (2 * np.exp(-q) + np.exp(-o))
    solved = coeff[:, None] / eigen
    b = 4.5 + 0.5 * (outside + coeff @ solved)
    determinant = log(len(y)) + np.log(eigen).sum(axis=0)
    beta = 2 * np.exp(-q) * (vh.T @ (s[:, None] * solved))
    return -0.5 * determinant - SHAPE * np.log(b), b, beta


def conditional(y, q, o, reference):
    """Log mass and scale plus a stack of mean, B, V and observed QB effects."""
    if reference:
        logmass, b, beta = projected(y, q, o)
        # One cold first unit is absent from the team columns.
        variance = np.sum(LOADINGS[:, :3] ** 2, axis=1)[:, None] / (
            0.5 * np.exp(q) + np.exp(o)
        ) + 2 * LOADINGS[:, 3:] ** 2 * np.exp(-q)
        gamma_ratio = factorial(10) * 4**11 * factorial(11) / (factorial(22) * sqrt(pi))
        bound = gamma_ratio * np.sqrt(b * variance)
        unresolved = b * variance / (SHAPE - 1)
    else:
        logmass, b, beta = grouped(y, q, o)
        bound, unresolved = BASIS.moments(q, o, SHAPE, b)
    # D has prior mean zero, but participates in both allocation moments.
    means = LOADINGS[:, :3] @ beta
    return logmass, b, np.vstack([means, bound, unresolved, beta])


def dense_control(y):
    """Compare every conditional quantity with a full coefficient fit and null basis."""
    z4 = np.pad(Z, ((0, 0), (0, 1)))
    x = np.column_stack([np.ones(len(y)), z4, z4, Z])
    d = system(x, [str(i) for i in range(x.shape[1])], 1)
    stats = response_stats(d, y)
    null = null_space(x[:, 1:])
    contrast = np.column_stack(
        [np.zeros(len(LOADINGS)), LOADINGS, LOADINGS, np.zeros((len(LOADINGS), 3))]
    )
    h = contrast[:, 1:] @ null
    worst = 0.0
    for qb in (4, 40, 400, 4000, 40000):
        for team in (4, 40, 400, 4000, 40000):
            penalty = np.array([0] + [qb] * 8 + [team] * 3)
            fit = cell(d, stats, penalty, None, contrast, 3, 4.5, need_games=False)
            cost = (null.T * penalty[1:]) @ null
            v = np.sum(h * np.linalg.solve(cost, h.T).T, axis=1)
            b = fit["posterior_scale"][0]
            a = fit["posterior_shape"]
            expected = np.r_[
                fit["log_likelihood"],
                b,
                fit["location"][:, 0],
                np.exp(gammaln(a - 0.5) - gammaln(a)) * np.sqrt(b * v),
                b * v / (a - 1),
                fit["mean"][1:4, 0] + fit["mean"][5:8, 0],
            ]
            for reference in (False, True):
                logmass, scale, values = conditional(y, np.log([qb]), np.log([team]), reference)
                actual = np.r_[logmass, scale, values[:, 0]]
                check(actual, expected, "dense conditional control")
                worst = max(
                    worst, float(np.max(abs(actual - expected) / np.maximum(1, abs(expected))))
                )
    return worst


def integrate(y, shift, order, *, reference=False):
    """Panel quadrature with bounded memory and separate mass normalization."""
    x, w = roots_legendre(order)
    points = (np.arange(-14, 14)[:, None] + 0.5 * (1 + x)).ravel()
    weight = np.tile(w / 2, 28) * np.exp(-0.5 * points**2) / sqrt(2 * pi)
    total = np.zeros(1 + 3 * len(LOADINGS) + 3)
    for start in range(0, len(points), 8):
        sl = slice(start, start + 8)
        a, b = np.broadcast_arrays(points[sl, None], points[None, :])
        if reference:
            a, b = (a - b) / sqrt(2), (a + b) / sqrt(2)
        q = log(400) + shift + 3 * a.ravel()
        o = log(400) + 3 * b.ravel()
        logmass, _, outputs = conditional(y, q, o, reference)
        mass = np.exp(logmass) * (weight[sl, None] * weight).ravel()
        total[0] += mass.sum()
        total[1:] += outputs @ mass
    if not np.isfinite(total).all() or total[0] <= 0:
        raise ValueError("unrepresentable synthetic evidence")
    result = np.r_[log(total[0]), total[1:] / total[0]]
    means, bound, variance = np.split(result[1:-3], 3)
    if np.any(bound <= 0) or np.any(variance <= 0) or np.any(bound**2 > variance * (1 + 1e-8)):
        raise ValueError("invalid integrated displacement moments")
    check(means[9:], means[LEFT] - means[RIGHT], "pair means")
    beta = np.r_[result[-3:], 0.0]
    games = np.stack([GAMES * (beta[:3] - weights @ beta)[:, None] for weights in WEIGHTS])
    check(games.sum(axis=2).ravel(), means[:9], "two-game ledger")
    if not (means[:9].min() < 0 < means[:9].max()):
        raise ValueError("missing positive or negative synthetic contribution")
    return result


def summarize(mean, bound, variance):
    def comparison(limits):
        gap = np.abs(mean) - limits
        return dict(below=int(np.sum(gap < -1e-8)), ties=int(np.sum(abs(gap) <= 1e-8)))

    return dict(
        mean_ep=mean.tolist(),
        bound_ep=bound.tolist(),
        allocation_variance_ep2=variance.tolist(),
        correct=comparison(bound),
        rms_control=comparison(np.sqrt(variance)),
    )


def run():
    design = pinned(
        "docs/QB_SYNTHETIC_POSTERIOR.md",
        "b688e1d6889fe68953398219d948bdae88291b799a07b51802e8ebe6fbd4b842",
    )
    y = np.concatenate(SCORES)
    worst = max(dense_control(y), dense_control(-y))
    cases = []
    for shift in (0.0, -log(4), log(4)):
        primary = integrate(y, shift, 20)
        coarse = integrate(y, shift, 12)
        reference = integrate(y, shift, 24, reference=True)
        negative = integrate(-y, shift, 20)
        signed = primary.copy()
        signed[1:19] *= -1
        signed[-3:] *= -1
        check(negative, signed, "negated response")
        check(coarse, primary, "panel resolution")
        check(primary, reference, "posterior reference")
        moments = np.split(primary[1:-3], 3)
        cases.append(
            dict(
                shift=shift,
                log_mass=float(primary[0]),
                max_resolution_error=float(np.max(abs(primary - coarse))),
                max_reference_error=float(np.max(abs(primary - reference))),
                max_sign_error=float(np.max(abs(negative - signed))),
                summaries={
                    name: {
                        kind: summarize(*(v[start + 3 * k : start + 3 * k + 3] for v in moments))
                        for kind, start in (("signed", 0), ("pairs", 9))
                    }
                    for k, name in enumerate(BENCHMARKS)
                },
            )
        )
    return dict(
        study="synthetic-qb-allocation-v1",
        design_sha256=sha256(design),
        script_sha256=sha256(Path(__file__).read_bytes()),
        ranking_ready=False,
        max_scaled_dense_error=worst,
        cases=cases,
    )


if __name__ == "__main__":
    print(json_bytes(run()).decode(), end="")
