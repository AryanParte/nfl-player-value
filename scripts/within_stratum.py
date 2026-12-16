"""One control slope per response, fitted for fixed stratum counts."""

import numpy as np

from nfl_value.stable_svd import control_svd


def _center(values, sizes):
    # Remove offsets before summation so even a constant nonbinary float
    # column is exactly zero and cannot be amplified by standardization.
    centered = values.copy()
    start = 0
    for size in sizes:
        block = centered[start : start + size]
        block -= block[0].copy()
        block -= block.mean(axis=0)
        start += size
    return centered


def fit_shared(features, responses, masses, counts, sizes, ridge):
    """Fit on component-contiguous training rows. Apply to *raw* controls."""
    h, y, m = (np.asarray(a, dtype=float) for a in (features, responses, masses))
    if (
        h.ndim != 2
        or y.ndim != 2
        or not min(*h.shape, *y.shape)
        or len(h) != len(y)
        or m.ndim != 1
        or not all(np.isfinite(a).all() for a in (h, y, m))
        or np.any(m <= 0)
        or not np.isclose(m.sum(), 1, atol=1e-12, rtol=0)
        or len(sizes) != len(m)
        or len(counts) != len(m)
        or any(type(n) is not int or n < 2 for n in sizes)
        or any(type(n) is not int or n < 1 for n in counts)
        or sum(sizes) != len(h)
        or not np.isfinite(ridge)
        or ridge <= 0
    ):
        raise ValueError("finite complete batches, masses, counts and positive ridge required")

    weights = m**2 / counts
    weights /= weights.sum()
    if not np.all(np.isfinite(weights) & (weights > 0)):
        raise ValueError("invalid normalized stratum weights")
    root = np.sqrt(np.repeat(weights / sizes, sizes))[:, None]
    design = root * _center(h, sizes)
    response = root * _center(y, sizes)
    scales = np.linalg.norm(design, axis=0)
    scales[scales == 0] = 1
    u, s, vt, evidence = control_svd(design / scales)
    denominator = s**2 + ridge * s[0] ** 2
    gain = np.divide(s, denominator, out=np.zeros_like(s), where=denominator > 0)
    beta = (vt.T @ (gain[:, None] * (u.T @ response))) / scales[:, None]
    residual = response - design @ beta
    if not np.isfinite(beta).all() or not np.isfinite(residual).all():
        raise ValueError("nonfinite shared regression")
    return beta, dict(
        stratum_weights=weights.tolist(),
        singular_values=s.tolist(),
        control_svd=evidence,
        relative_ridge=ridge,
        training_residual_rms=np.linalg.norm(residual, axis=0).tolist(),
    )
