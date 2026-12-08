"""Conditional interpolation with an unbiased randomized residual correction."""

import numpy as np
from scipy.special import gammaincinv, ndtri, stdtrit
from scipy.stats import qmc

from nfl_value.component_allocation import power_two, weighted_total
from nfl_value.control_variates import METHOD
from nfl_value.two_level_reference import sampling_hash
from scripts.conditional_axis import conditional_parameters, conditional_points


def interpolate(anchors, uniforms):
    """Exact integral and value of midpoint-linear interpolation with constant tails."""
    a, u = np.asarray(anchors, float), np.asarray(uniforms, float)
    if (
        a.ndim != 3
        or len(a) == 0
        or a.shape[1] < 2
        or a.shape[2] < 1
        or u.shape != (len(a),)
        or not np.isfinite(a).all()
        or not np.isfinite(u).all()
        or np.any((u <= 0) | (u >= 1))
    ):
        raise ValueError("finite anchor vectors and interior rowwise uniforms required")
    position = len(a[0]) * u - 0.5
    left = np.clip(np.floor(position).astype(int), 0, a.shape[1] - 2)
    fraction = np.clip(position - left, 0, 1)[:, None]
    row = np.arange(len(a))
    at_u = (1 - fraction) * a[row, left] + fraction * a[row, left + 1]
    return a.mean(axis=1), at_u


def profiles(function, sampling, component, axis, retained, uniforms, anchors, fitted=None):
    parts = sampling.components(METHOD)
    if (
        type(component) is not int
        or not 0 <= component < len(parts)
        or type(anchors) is not int
        or anchors < 2
    ):
        raise ValueError("known component and fixed integer anchor count required")
    part = parts[component]
    y, u = np.asarray(retained, float), np.asarray(uniforms, float)
    keep, location, scale, df = conditional_parameters(part, axis, y)
    if u.shape != (len(y),) or np.any(~np.isfinite(u) | (u <= 0) | (u >= 1)):
        raise ValueError("independent interior conditional residual coordinates required")
    knots = (np.arange(anchors) + 0.5) / anchors
    fixed = conditional_points(part, axis, y, knots)
    random = np.empty((len(y), len(keep) + 1))
    random[:, keep] = y
    random[:, axis] = location + scale * (ndtri(u) if df is None else stdtrit(df, u))
    points = np.concatenate([fixed, random[:, None, :]], axis=1).reshape(-1, len(keep) + 1)
    logq = sampling.logpdf(points, METHOD)
    values = np.asarray(function(points, logq), float)
    if (
        values.ndim != 2
        or values.shape[0] != len(points)
        or values.shape[1] < 1
        or not np.isfinite(values).all()
    ):
        raise ValueError("finite complete functional family required")
    if fitted is not None:
        if fitted.basis.sampling_sha256 != sampling_hash(sampling):
            raise ValueError("control belongs to a different proposal")
        adjustment = fitted.adjustment(points, logq)
        if adjustment.shape != values.shape or not np.isfinite(adjustment).all():
            raise ValueError("invalid conditional control adjustment")
        values = values - adjustment
    values = values.reshape(len(y), anchors + 1, -1)
    average, approximated = interpolate(values[:, :anchors], u)
    residual = values[:, -1] - approximated
    return average, residual


def integrate(function, sampling, *, axis, anchors, counts, replicates, entropy, fitted=None):
    parts = sampling.components(METHOD)
    if (
        type(replicates) is not int
        or replicates < 2
        or len(counts) != len(parts)
        or not all(power_two(n) for n in counts)
        or not entropy
        or any(type(e) is not int or e < 0 for e in entropy)
        or type(anchors) is not int
        or anchors < 2
        or not power_two(anchors + 1)
    ):
        raise ValueError("complete power-of-two work and independent entropy required")
    fixed_rows, residual_rows, width = [], [], None
    for rep in range(replicates):
        fixed_parts, residual_parts = [], []
        for j, part in enumerate(parts):
            _, mean, covariance, df = part
            d = len(mean)
            keep, _, _, _ = conditional_parameters(part, axis, np.zeros((1, d - 1)))
            rng = np.random.default_rng(np.random.SeedSequence([*entropy, rep, j]))
            u = qmc.Sobol(d=d + 1, scramble=True, bits=52, seed=rng).random_base2(
                counts[j].bit_length() - 1
            )
            if np.any((u <= 0) | (u >= 1)):
                raise ValueError("non-interior randomized coordinate")
            z = ndtri(u[:, : d - 1])
            if df is not None:
                z *= np.sqrt(df / (2 * gammaincinv(df / 2, u[:, d - 1])))[:, None]
            retained = (
                np.asarray(mean)[keep]
                + z @ np.linalg.cholesky(np.asarray(covariance)[np.ix_(keep, keep)]).T
            )
            average, residual = profiles(
                function, sampling, j, axis, retained, u[:, d], anchors, fitted
            )
            if width is not None and average.shape[1] != width:
                raise ValueError("functional family changes between components")
            width = average.shape[1]
            fixed_parts.append(average.mean(axis=0))
            residual_parts.append(residual.mean(axis=0))
        fixed_rows.append(fixed_parts)
        residual_rows.append(residual_parts)
    masses = [p[0] for p in parts]
    average, residual = (weighted_total(x, masses) for x in (fixed_rows, residual_rows))
    return dict(
        anchor=average,
        residual=residual,
        coarse=average + residual,
        target_evaluations=replicates * sum(counts) * (anchors + 1),
    )
