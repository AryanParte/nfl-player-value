"""One-coordinate proposal conditioning; experimental, not an admitted estimator."""

from functools import lru_cache

import numpy as np
from scipy.special import gammaincinv, ndtri, roots_legendre, stdtrit
from scipy.stats import qmc

from nfl_value.component_allocation import power_two, weighted_total
from nfl_value.control_variates import METHOD


def conditional_parameters(part, axis, retained):
    """Return conditional location, scale and df (Student scale is not variance)."""
    _, mean, scale, df = part
    mean, scale, retained = map(lambda x: np.asarray(x, float), (mean, scale, retained))
    d = len(mean)
    if (
        mean.shape != (d,)
        or d < 2
        or scale.shape != (d, d)
        or type(axis) is not int
        or not 0 <= axis < d
        or retained.ndim != 2
        or retained.shape[1] != d - 1
        or len(retained) < 1
        or not all(np.isfinite(x).all() for x in (mean, scale, retained))
        or not np.allclose(scale, scale.T, rtol=0, atol=1e-12)
        or (df is not None and (not np.isfinite(df) or df <= 0))
    ):
        raise ValueError("finite symmetric component and complete retained coordinates required")
    np.linalg.cholesky(scale)
    keep = [j for j in range(d) if j != axis]
    marginal = scale[np.ix_(keep, keep)]
    cross = scale[keep, axis]
    delta = retained - mean[keep]
    solved = np.linalg.solve(marginal, cross)
    location = mean[axis] + delta @ solved
    schur = scale[axis, axis] - cross @ solved
    squared = np.full(len(retained), schur)
    conditional_df = None
    if df is not None:
        mahalanobis = np.sum(delta * np.linalg.solve(marginal, delta.T).T, axis=1)
        conditional_df = df + len(keep)
        squared *= (df + mahalanobis) / conditional_df
    if np.any(squared <= 0) or not np.isfinite([location, squared]).all():
        raise ValueError("conditional component is not representable")
    return keep, location, np.sqrt(squared), conditional_df


def conditional_points(part, axis, retained, uniforms):
    retained, uniforms = np.asarray(retained, float), np.asarray(uniforms, float)
    keep, location, scale, df = conditional_parameters(part, axis, retained)
    if (
        uniforms.ndim != 1
        or len(uniforms) < 1
        or np.any(~np.isfinite(uniforms) | (uniforms <= 0) | (uniforms >= 1))
    ):
        raise ValueError("strictly interior finite conditional quantiles required")
    z = ndtri(uniforms) if df is None else stdtrit(df, uniforms)
    points = np.empty((len(retained), len(uniforms), len(keep) + 1))
    points[:, :, keep] = retained[:, None, :]
    points[:, :, axis] = location[:, None] + scale[:, None] * z
    if not np.isfinite(points).all():
        raise ValueError("conditional quantiles are not representable")
    return points


@lru_cache(maxsize=16)
def rule(order):
    if type(order) is not int or order < 2:
        raise ValueError("integer inner quadrature order >=2 required")
    nodes, weights = roots_legendre(order)
    return (nodes + 1) / 2, weights / 2


def integrate_profiles(function, sampling, component, axis, retained, order):
    """Full-proposal integrand, no assumption that a control is conditionally zero."""
    parts = sampling.components(METHOD)
    if type(component) is not int or not 0 <= component < len(parts):
        raise ValueError("known ordered mixture component required")
    nodes, weights = rule(order)
    points = conditional_points(parts[component], axis, retained, nodes)
    flat = points.reshape(-1, points.shape[-1])
    values = np.asarray(function(flat, sampling.logpdf(flat, METHOD)), float)
    if (
        values.ndim != 2
        or values.shape[0] != len(flat)
        or values.shape[1] < 1
        or not np.isfinite(values).all()
    ):
        raise ValueError("finite complete vector integrand required")
    return np.einsum("i,jik->jk", weights, values.reshape(len(points), order, -1))


def replicate_integrals(
    function, sampling, *, axis, order, counts, replicates, entropy, maximum_evaluations
):
    """Experimental outer scrambled nets; their intervals omit any inner-rule bias."""
    parts = sampling.components(METHOD)
    rule(order)
    if (
        type(replicates) is not int
        or replicates < 2
        or len(counts) != len(parts)
        or not all(power_two(n) for n in counts)
        or not entropy
        or any(type(x) is not int or x < 0 for x in entropy)
        or type(maximum_evaluations) is not int
    ):
        raise ValueError("complete independent replicate and outer-node specification required")
    requested = order * replicates * sum(counts)
    if requested > maximum_evaluations:
        raise ValueError("inner target evaluations exceed declared work budget")
    rows, width = [], None
    for rep in range(replicates):
        components = []
        for j, part in enumerate(parts):
            _, mean, covariance, df = part
            d = len(mean)
            keep, _, _, _ = conditional_parameters(part, axis, np.zeros((1, d - 1)))
            rng = np.random.default_rng(np.random.SeedSequence([*entropy, rep, j]))
            u = qmc.Sobol(d=d, scramble=True, bits=52, seed=rng).random_base2(
                counts[j].bit_length() - 1
            )
            if np.any((u <= 0) | (u >= 1)):
                raise ValueError("non-interior randomized outer coordinate")
            z = ndtri(u[:, : d - 1])
            if df is not None:
                z *= np.sqrt(df / (2 * gammaincinv(df / 2, u[:, -1])))[:, None]
            retained = (
                np.asarray(mean)[keep]
                + z @ np.linalg.cholesky(np.asarray(covariance)[np.ix_(keep, keep)]).T
            )
            values = integrate_profiles(function, sampling, j, axis, retained, order)
            if width is not None and values.shape[1] != width:
                raise ValueError("functional family changed across component nets")
            width = values.shape[1]
            components.append(values.mean(axis=0))
        rows.append(components)
    rows = np.asarray(rows)
    return dict(
        components=rows,
        values=weighted_total(rows, [p[0] for p in parts]),
        target_evaluations=requested,
        inner_error_included=False,
        numerical_certified=False,
    )
