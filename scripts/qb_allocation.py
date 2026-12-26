"""Sensitivity to joint prior mean shifts that preserve the archived QB design."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_triangular
from scipy.special import gammaln

from nfl_value.variance_mixture import moments


TOL = 1e-8


def check(actual, expected, label):
    reference = np.asarray(expected)
    if (reference.ndim and reference.shape != np.shape(actual)) or (
        not np.all(np.isfinite(actual))
        or not np.all(np.isfinite(reference))
        or np.any(np.abs(np.asarray(actual) - reference) > TOL * np.maximum(1, abs(reference)))
    ):
        raise ValueError(f"{label} mismatch")


def scale_moments(shape, scales):
    """E[sigma] and E[sigma²] for inverse-gamma residual variances."""
    scales = np.asarray(scales, dtype=float)
    if not np.isfinite(shape) or shape <= 1 or not np.isfinite(scales).all() or np.any(scales <= 0):
        raise ValueError("proper positive finite scale moments required")
    mean = np.sqrt(scales) * np.exp(gammaln(shape - 0.5) - gammaln(shape))
    second = scales / (shape - 1)
    if (
        np.any(mean <= 0)
        or not np.isfinite(second).all()
        or not np.isfinite(mean).all()
        or np.any(mean**2 > second * (1 + TOL))
    ):
        raise ValueError("invalid residual scale moments")
    return mean, second


def coefficient_basis(prepared, rank):
    """Independent null basis from the design, without player/team graph labels."""
    indices = np.array(
        [
            i
            for i, name in enumerate(prepared.names)
            if name.startswith(("qb/", "innovation/", "offense/"))
        ]
    )
    gram = prepared.gram[np.ix_(indices, indices)]
    values, vectors = np.linalg.eigh(gram)
    if (
        values[-1] <= 0
        or values[0] < -TOL * values[-1]
        or any(np.count_nonzero(values > cut * values[-1]) != rank for cut in (1e-11, 1e-9))
    ):
        raise ValueError("inconsistent coefficient rank")
    basis = vectors[:, : len(indices) - rank]
    check(prepared.x[:, indices] @ basis, 0, "neutral coefficient basis")
    return indices, basis


def coordinates(precision, loadings):
    """Rows have squared lengths h K^-1 h' and preserve all shared covariances."""
    return solve_triangular(np.linalg.cholesky(precision), loadings.T, lower=True).T


def joint_geometry(graph, prepared, matrix, basis, cell, anchor):
    """Check the projected covariance and realize the anchor in coefficient space."""
    indices, null = basis
    p = cell["precision"]
    k = graph.qb_precision_matrix * p["qb"] + np.diag(graph.teams * p["offense"])
    u = coordinates(k, graph.shifts)
    penalty = cell["penalty"][indices]
    cost = (null.T * penalty) @ null
    effect = matrix[:, indices] @ null
    other = coordinates(cost, effect)
    check(other @ other.T, u @ u.T, "joint shift covariance")

    length = np.linalg.norm(u[anchor])
    if length <= 1e-12:
        return u, np.zeros(len(u)), 0.0
    step = null @ np.linalg.solve(cost, effect[anchor]) / length
    movement = prepared.x[:, indices] @ step
    check(movement, 0, "fitted play movement")
    check(np.dot(step * penalty, step), 1, "joint cost")
    offsets = matrix[:, indices] @ step
    check(offsets, u @ u[anchor] / length, "common allocation")
    check(offsets[anchor], length, "anchor")
    return u, offsets, float(np.max(np.abs(movement)))


@dataclass(frozen=True)
class Stress:
    mean: np.ndarray
    radius_one_ep: np.ndarray
    pair_radius_one_ep: np.ndarray
    common_ep: np.ndarray
    variance: np.ndarray
    allocation: np.ndarray
    other_conditional: np.ndarray
    between_cells: np.ndarray
    max_play_change: float


def stress(prepared, matrix, graph, fit, cells, pairs, anchor):
    """Exact finite mixture. Group only cells with identical allocation geometry."""
    left, right = pairs
    if (
        fit["weights"].shape != (len(cells), 1)
        or fit["scale"].shape != (len(cells), 1)
        or fit["location"].shape != (len(cells), len(matrix), 1)
        or fit["diagonal"].shape != (len(cells), len(matrix))
    ):
        raise ValueError("fit arrays must align with all cells and contrasts")
    weights = fit["weights"][:, 0]
    if not np.isfinite(weights).all() or np.any(weights < 0) or abs(weights.sum() - 1) > 1e-12:
        raise ValueError("one normalized response with all variance settings required")
    scale, scale2 = scale_moments(fit["shape"], fit["scale"][:, 0])
    mean, variance = moments(fit)
    mean, variance = mean[:, 0], variance[:, 0]
    if len(mean) != len(matrix) or np.any(variance <= 0):
        raise ValueError("positive contrast variances required")
    basis = coefficient_basis(prepared, graph.rank)
    grouped = {}
    for i, c in enumerate(cells):
        p = c["precision"]
        grouped.setdefault((p["qb"], p["offense"]), []).append(i)
    bound = np.zeros_like(mean)
    pair_bound = np.zeros(len(left))
    common = np.zeros_like(mean)
    allocation = np.zeros_like(mean)
    remaining = np.zeros_like(mean)
    largest = 0.0
    for group in grouped.values():
        u, offsets, change = joint_geometry(graph, prepared, matrix, basis, cells[group[0]], anchor)
        largest = max(largest, change)
        mass = weights[group] @ scale[group]
        sq = np.sum(u**2, axis=1)
        bound += mass * np.sqrt(sq)
        pair_bound += mass * np.linalg.norm(u[left] - u[right], axis=1)
        common += mass * offsets
        variance_weights = weights[group] * scale2[group]
        allocation += variance_weights.sum() * sq
        remainder = fit["diagonal"][group] - sq
        if np.any(remainder < -TOL * np.maximum(1, fit["diagonal"][group])):
            raise ValueError("allocation exceeds conditional variance")
        remaining += variance_weights @ remainder
    between = weights @ (fit["location"][:, :, 0] - mean) ** 2
    check(allocation + remaining + between, variance, "total variance")
    check(common[anchor], bound[anchor], "integrated anchor")
    for shifts, limits in ((common, bound), (common[left] - common[right], pair_bound)):
        if not np.isfinite(limits).all() or np.any(abs(shifts) > limits + TOL):
            raise ValueError("shared scenario exceeds targeted bound")
    return Stress(
        mean, bound, pair_bound, common, variance, allocation, remaining, between, largest
    )


def distribution(values):
    if not len(values):
        return None
    if not np.isfinite(values).all():
        raise ValueError("nonfinite diagnostic")
    return [float(f(values)) for f in (np.min, np.median, np.mean, np.max)]


def report(mean, bound, shift):
    """One bound per target. Common +/- scenarios move all targets jointly."""
    if (
        mean.shape != bound.shape
        or mean.shape != shift.shape
        or not np.isfinite([mean, bound, shift]).all()
        or np.any(bound < 0)
        or np.any(abs(shift) > bound + TOL)
    ):
        raise ValueError("invalid sensitivity arrays")
    baseline = np.abs(mean) > TOL
    movable = bound > 1e-12
    margin = np.abs(mean) - bound

    def reversals(signed):
        return int(np.sum(baseline & (np.sign(mean) * (mean + signed) < -TOL)))

    return {
        "targets": len(mean),
        "baseline_ties": int(np.sum(~baseline)),
        "invariant": int(np.sum(~movable)),
        "bound_ep": distribution(bound),
        "radius_to_zero": distribution(np.abs(mean[movable]) / bound[movable]),
        "finite_radii": int(movable.sum()),
        "unit_boundary": int(np.sum(baseline & (abs(margin) <= TOL))),
        "shared_plus_ties": int(np.sum(abs(mean + shift) <= TOL)),
        "shared_minus_ties": int(np.sum(abs(mean - shift) <= TOL)),
        "individual_reversals": int(np.sum(baseline & (margin < -TOL))),
        "shared_plus_reversals": reversals(shift),
        "shared_minus_reversals": reversals(-shift),
    }
