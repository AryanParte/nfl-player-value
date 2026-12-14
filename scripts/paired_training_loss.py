"""Analytical follow-up only. The frozen study imports none of this module."""

import numpy as np


def variance_pair(first, second):
    """Estimate coordinate variances from two independent, marginally correct nets."""
    a, b = np.asarray(first, float), np.asarray(second, float)
    if a.ndim != 2 or a.shape != b.shape or min(a.shape) < 1 or not np.isfinite([a, b]).all():
        raise ValueError("two complete finite training nets required")
    m, n = a.mean(axis=0), b.mean(axis=0)
    variance = 0.5 * (np.mean((a - m) ** 2, axis=0) + np.mean((b - n) ** 2, axis=0) + (m - n) ** 2)
    if not np.isfinite(variance).all():
        raise ValueError("nonfinite variance")
    return variance


def shared_layout(physical, combined):
    """Map stratum slots to training batches. Weights and integration counts stay separate."""
    if len(physical) != 8 or len(combined) != 10:
        raise ValueError("eight physical and two additional mapped strata required")

    def same(a, b):
        return a[3] == b[3] and np.array_equal(a[1], b[1]) and np.array_equal(a[2], b[2])

    if (
        not all(same(a, b) for a, b in zip(physical, combined))
        or physical[3][3] is not None
        or not same(physical[3], physical[7])
    ):
        raise ValueError("shared training requires identical physical laws and reference Gaussian")
    slots = (0, 1, 2, 3, 4, 5, 6, 3)
    return slots, (*slots, 7, 8)


def paired_responses(raw, log_physical, log_blend, physical_control, blend_control):
    """Reuse a signed target numerator on the same physical points, before controls."""
    y, a, b = map(lambda x: np.asarray(x, float), (raw, physical_control, blend_control))
    q0, q = np.asarray(log_physical, float), np.asarray(log_blend, float)
    if (
        y.ndim != 2
        or min(y.shape) < 1
        or y.shape != a.shape
        or y.shape != b.shape
        or q0.shape != q.shape
        or q.shape != (len(y),)
        or not np.isfinite([y, a, b]).all()
        or not np.isfinite([q0, q]).all()
        or np.any(q0 - q > np.log(2) + 1e-12)
    ):
        raise ValueError("finite paired responses and full protected density required")
    with np.errstate(over="raise", invalid="raise"):
        return y - a, y * np.exp(q0 - q)[:, None] - b
