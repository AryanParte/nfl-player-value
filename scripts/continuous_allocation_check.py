"""Numerical controls for the QB prior. Never estimate or evaluate a player score."""

import json
from math import exp, log, pi, sqrt
from pathlib import Path
import socket

import numpy as np
import scipy
from scipy.integrate import quad_vec
from scipy.linalg import solve_triangular
from scipy.special import ndtr, roots_legendre

from nfl_value.continuous_cli import load_context
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts.continuous_allocation import AllocationBasis
from scripts.qb_allocation import distribution
from scripts.qb_allocation_study import pinned
from scripts.qb_components import incidence
from scripts.qb_support_study import BENCHMARKS, PLAN, contrasts


LIMIT = 1e-8
SD = 3.0
CENTER = log(400.0)
POWERS = np.array([0.5, 1.0])
# Independent closed forms with sigma² ~ inverse-gamma(3, 4.5).
RESIDUAL = np.array([sqrt(4.5) * 3 * sqrt(pi) / 8, 4.5 / 2])


def targets(rows, pairs):
    left, right = pairs
    return np.vstack((rows, rows[left] - rows[right]))


def direct(graph, pairs, weight):
    """Original Cholesky coordinates. Subtract rows after solving."""
    k = graph.qb_precision_matrix + weight * np.diag(graph.teams)
    transformed = solve_triangular(np.linalg.cholesky(k), graph.shifts.T, lower=True).T
    return np.sum(targets(transformed, pairs) ** 2, axis=1)


def relative(actual, expected, scale):
    if (
        not np.isfinite(actual).all()
        or not np.isfinite(expected).all()
        or not np.isfinite(scale).all()
        or np.any(scale < 0)
    ):
        raise ValueError("invalid numerical comparison")
    delta = abs(actual - expected)
    if np.any(delta[scale == 0] != 0):
        raise ValueError("zero loading must cancel exactly")
    return float(np.max(np.divide(delta, scale, out=np.zeros_like(delta), where=scale > 0)))


def checked_moments(mean, second, active):
    for values in (mean, second):
        if (
            not np.isfinite(values).all()
            or np.any(values[active] <= 0)
            or np.any(values[~active] != 0)
        ):
            raise ValueError("invalid integrated moments")
    if np.any(mean**2 > second * (1 + LIMIT)):
        raise ValueError("integrated second moment is too small")


def rotation(basis, shift, order):
    """Integrate the common scale analytically and panel the normal difference."""
    grid, weights = roots_legendre(order)
    x = (np.arange(-14, 14)[:, None] + (1 + grid) / 2).ravel()
    w = np.tile(weights / 2, 28) * np.exp(-0.5 * x**2) / sqrt(2 * pi)
    result = np.zeros((2, len(basis.energy)))
    for start in range(0, len(x), 32):
        sl = slice(start, start + 32)
        z = SD / sqrt(2) * x[sl] - shift / 2
        for i, values in enumerate(basis.moments(-z, z, 3, np.full(len(z), 4.5))):
            result[i] += values @ w[sl]
    return result * np.exp(-POWERS * (CENTER + shift / 2) + POWERS**2 * SD**2 / 4)[:, None]


def tilt(graph, pairs, shift, upper):
    """Tilt the QB marginal instead of separating the common log scale."""
    outputs, diagnostics = [], []
    for p in POWERS:

        def integrand(x, power=p):
            ratio = exp(-shift + power * SD**2 + sqrt(2) * SD * x)
            energy = direct(graph, pairs, ratio)
            normalized = np.divide(energy, upper, out=np.zeros_like(energy), where=upper > 0)
            if np.any(energy[upper == 0] != 0) or np.any(normalized > 1 + LIMIT):
                raise ValueError("direct calculation exceeded QB-only envelope")
            return normalized**power * exp(-x * x / 2) / sqrt(2 * pi)

        integral, error, info = quad_vec(
            integrand,
            -14,
            14,
            epsabs=2e-11,
            epsrel=2e-11,
            norm="max",
            limit=256,
            workers=1,
            quadrature="gk21",
            full_output=True,
        )
        if not info.success or not np.isfinite(error):
            raise ValueError(f"reference integration failed: {info.message}")
        diagnostics.append(dict(evaluations=int(info.neval), estimated_error=float(error)))
        outputs.append(integral)
    return np.stack(outputs), diagnostics


def grid_error(basis, graph, pairs, precisions):
    worst = 0.0
    for q in precisions:
        for o in precisions:
            energy = direct(graph, pairs, o / q) / q
            expected = RESIDUAL[:, None] * energy[None, :] ** POWERS[:, None]
            actual = np.array(basis.moments([log(q)], [log(o)], 3, [4.5]))[:, :, 0]
            worst = max(worst, relative(actual, expected, expected))
    return worst


def summarize(values, players):
    mean, variance = values
    pairs = players * (players - 1) // 2
    out = {}
    for i, key in enumerate(BENCHMARKS):
        out[key] = {}
        for label, size, offset in (
            ("signed", players, 0),
            ("pairs", pairs, len(BENCHMARKS) * players),
        ):
            sl = slice(offset + i * size, offset + (i + 1) * size)
            nonzero = mean[sl] > 0
            out[key][label] = {
                "targets": size,
                "nonzero": int(nonzero.sum()),
                "rms_over_mean": distribution(np.sqrt(variance[sl][nonzero]) / mean[sl][nonzero]),
            }
    return out


def evaluate(graph, players, plan, grid):
    i, j = np.triu_indices(players, 1)
    pairs = tuple(np.concatenate([a + k * players for k in range(len(BENCHMARKS))]) for a in (i, j))
    basis = AllocationBasis.build(
        graph.qb_precision_matrix, graph.teams, targets(graph.shifts, pairs)
    )
    upper = direct(graph, pairs, 0)
    tail = float(ndtr(-14 + SD / sqrt(2)) + ndtr(-14 - SD / sqrt(2)))
    node_error = grid_error(basis, graph, pairs, grid)
    if tail >= 1e-25 or node_error > LIMIT:
        raise ValueError(f"tail or finite control mismatch: {tail}, {node_error}")
    rows, central = [], None
    for shift in [0.0, *plan["qb_prior_mean_shifts"]]:
        scale = (RESIDUAL * np.exp(-POWERS * (CENTER + shift) + POWERS**2 * SD**2 / 2))[:, None]
        envelope = scale * upper[None, :] ** POWERS[:, None]
        coarse = rotation(basis, shift, 12)
        fine = rotation(basis, shift, 20)
        normalized, diagnostics = tilt(graph, pairs, shift, upper)
        ref = normalized * envelope
        for arr in [coarse, fine, ref]:
            checked_moments(*arr, basis.nonzero)
        errors = {
            "resolution": relative(coarse, fine, envelope),
            "direct": relative(fine, ref, envelope),
            "direct_relative": relative(fine, ref, ref),
        }
        if max(errors["resolution"], errors["direct"]) > LIMIT:
            raise ValueError(f"integral check failed: {errors}")
        if shift == 0:
            central = fine
        elif np.any(np.sign(shift) * (fine - central) > LIMIT * envelope):
            raise ValueError("stronger QB precision increased sensitivity")
        rows.append(
            dict(
                shift=shift,
                errors=errors,
                quadrature=diagnostics,
                summaries=summarize(fine, players),
            )
        )
    return dict(
        targets=len(upper),
        max_grid_relative_error=node_error,
        normalized_tail_bound=tail,
        priors=rows,
    )


def run():
    design = pinned(
        "docs/QB_CONTINUOUS_CHECK_DESIGN.md",
        "c2e4e33cf4dab755a0e15c5cd0981e6e79650a20045df33cf6eba3ff8b3b6479",
    )
    plan = json.loads(
        pinned(PLAN, "c3c344da3f999af64240fc69bb085ea49fc7aacfc43d9eefb25ebbf77d0da869")
    )
    ctx = load_context(
        SnapshotStore("data/raw/source-snapshots"),
        SnapshotStore("data/derived/offensive-inputs"),
        SnapshotStore("data/derived/multiseason"),
        plan,
    )
    parent = ctx["parent"]["plan"]
    if (
        plan["log_precision_mean"] != CENTER
        or plan["log_precision_sd"] != SD
        or (parent["noise_prior_shape"], parent["noise_prior_scale"]) != (3, 4.5)
        or parent["precision_grid"] != [4, 40, 400, 4000, 40000]
    ):
        raise ValueError("wrong prior or grid")
    d, matrix, counts = contrasts(ctx)
    graph = incidence(ctx["rows"], d.names, matrix)
    return {
        "study": "qb-allocation-prior-v1",
        "ranking_ready": False,
        "scope": "Prior-only numerical controls. No archived posterior transfer or calibration.",
        "design_sha256": sha256(design),
        "parent_report": plan["parent_report"],
        "training_rows_sha256": ctx["models"]["evolving"]["training_rows_sha256"],
        "scripts": {
            name: sha256(Path("scripts", name).read_bytes())
            for name in (
                "continuous_allocation.py",
                "continuous_allocation_check.py",
                "qb_components.py",
                "qb_support_study.py",
                "qb_allocation.py",
                "qb_allocation_study.py",
            )
        },
        "environment": {"numpy": np.__version__, "scipy": scipy.__version__},
        "summary_order": ["min", "median", "mean", "max"],
        **evaluate(graph, len(counts), plan, parent["precision_grid"]),
    }


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
