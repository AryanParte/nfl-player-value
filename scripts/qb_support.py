"""Fixed-design uncertainty of QB contrasts. No observed responses or player scores."""

from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr, ndtri

from nfl_value.variance_mixture import cell, response_stats


@dataclass(frozen=True)
class Support:
    prior: np.ndarray
    repeated: dict[int, np.ndarray]
    floor: np.ndarray
    oracle_floor: np.ndarray
    error_terms: dict[str, np.ndarray]
    rank: int
    oracle_rank: int
    solver_error: float
    decomposition_error: float


def _spectrum(gram, contrasts):
    """Partition contrast energy only when rank is stable at all frozen cutoffs."""
    eigen, vectors = np.linalg.eigh((gram + gram.T) / 2)
    if not np.isfinite(eigen).all() or eigen[0] < -1e-10 * eigen[-1]:
        raise ValueError("invalid projected Gram spectrum")
    ranks = {int(np.sum(eigen > r * eigen[-1])) for r in (1e-11, 1e-10, 1e-9)}
    if len(ranks) != 1:
        raise ValueError("ambiguous projected rank")
    rank = ranks.pop()
    rotated = contrasts @ vectors
    floor = np.sum(rotated[:, : len(eigen) - rank] ** 2, axis=1)
    return rank, floor, eigen, vectors, rotated


def support(prepared, contrasts, qb_precision):
    """Use unit residual variance and the declared QB and non-QB precisions."""
    f = prepared.fixed_count
    n = len(prepared.names)
    matrix = np.asarray(contrasts, dtype=float)
    if (
        matrix.ndim != 2
        or not len(matrix)
        or matrix.shape[1] != n
        or not np.isfinite(matrix).all()
        or np.any(matrix[:, :f])
        or qb_precision not in (100, 400, 1600)
    ):
        raise ValueError("invalid contrast or assumed precision")
    groups = np.array(
        [name.split("/")[0] for name in prepared.names[f:]] + ["game"] * len(prepared.game_names)
    )
    qb = np.isin(groups, ("qb", "innovation"))
    keep = qb | (groups == "offense")
    if (
        not qb.any()
        or not set(groups) <= {"qb", "innovation", "offense", "defense", "game"}
        or np.any(matrix[:, f:][:, ~qb[: n - f]])
    ):
        raise ValueError("QB and innovation contrasts required")
    precision = np.where(qb, qb_precision, 400.0)
    scale = 1 / np.sqrt(precision)
    r = np.pad(matrix[:, f:], ((0, 0), (0, len(prepared.game_names)))) * scale
    prior = np.sum(r**2, axis=1)
    if not np.isfinite(prior).all() or np.any(prior <= 0):
        raise ValueError("positive finite prior variance required")

    gram = np.block(
        [
            [prepared.gram, prepared.game_x.T],
            [prepared.game_x, np.diag(prepared.game_counts)],
        ]
    )
    unprojected = gram[f:, f:] * scale * scale[:, None]
    cross = gram[:f, f:] * scale
    h = unprojected - cross.T @ np.linalg.solve(gram[:f, :f], cross)
    rank, floor, eigen, vectors, rotated = _spectrum(h, r)
    repeated = {k: np.sum(rotated**2 / (1 + k * eigen), axis=1) for k in (1, 2, 10)}
    # If the offsets are known the context must not be projected out again.
    oracle_rank, oracle_floor, *_ = _spectrum(unprojected[np.ix_(keep, keep)], r[:, keep])

    loadings = (rotated / (1 + eigen)) @ vectors.T
    terms = {
        group: np.sum(loadings[:, groups == group] ** 2, axis=1)
        for group in ("qb", "innovation", "offense", "defense", "game")
    }
    terms["noise"] = np.sum((loadings @ h) * loadings, axis=1)

    # The existing solver integrates out game effects via a different factorization.
    # Its diagonal is in residual-variance units, independent of the placeholder y.
    reference = cell(
        prepared,
        response_stats(prepared, np.zeros(prepared.x.shape[0])),
        np.r_[np.zeros(f), precision[: n - f]],
        400.0 if prepared.game_names else None,
        matrix,
        3.0,
        4.5,
        need_games=False,
    )["diagonal"]
    solver_error = float(np.max(abs(reference - repeated[1]) / prior))
    decomposition_error = float(np.max(abs(sum(terms.values()) - repeated[1]) / prior))
    ordered = np.stack([oracle_floor, floor, repeated[10], repeated[2], repeated[1], prior])
    if (
        not np.isfinite([solver_error, decomposition_error]).all()
        or not np.isfinite(ordered).all()
        or np.any(np.diff(ordered, axis=0) < -1e-8 * prior)
        or np.any(terms["noise"] < -1e-8 * prior)
        or max(solver_error, decomposition_error) > 1e-8
    ):
        raise ValueError("inconsistent variance decomposition or replication bounds")
    return Support(
        prior,
        repeated,
        floor,
        oracle_floor,
        terms,
        rank,
        oracle_rank,
        solver_error,
        decomposition_error,
    )


def inclusion(result):
    """Analytical marginal coverage when the estimator stays fixed."""
    current = result.repeated[1]
    terms = result.error_terms
    matched = sum(terms.values())
    variances = {"matched": matched}
    for label, component in (
        ("qb_pair", terms["qb"] + terms["innovation"]),
        ("offense", terms["offense"]),
    ):
        for factor in (0.25, 4):
            variances[f"{label}_x{factor}"] = matched + (factor - 1) * component
    if not all(np.isfinite(v).all() and np.all(v > 0) for v in variances.values()):
        raise ValueError("invalid stressed error variance")
    probabilities = {
        key: 2 * ndtr(ndtri(0.975) * np.sqrt(current / variance)) - 1
        for key, variance in variances.items()
    }
    if not np.allclose(probabilities["matched"], 0.95, rtol=0, atol=1e-10):
        raise ValueError("matched-law coverage mismatch")
    return probabilities
