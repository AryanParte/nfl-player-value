"""Bounded known-expectation component controls; research only, no score admission."""

from itertools import combinations

import numpy as np
from scipy.special import ndtr, stdtr

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.stable_svd import validate_svd_evidence
from scripts.control_capacity import capacity_diagnostic
from scripts.family_controls import fit_coefficients


def array_hash(value):
    return sha256(np.asarray(value, dtype="<f8").tobytes())


class QuantileControls:
    """Every feature has expectation zero under this one proposal component."""

    def __init__(self, part, order, knots):
        mass, mean, scale, df = part
        mean, scale, knots = map(lambda a: np.asarray(a, float), (mean, scale, knots))
        d = len(mean)
        if (
            mean.shape != (d,)
            or d < 1
            or scale.shape != (d, d)
            or not np.isfinite(mean).all()
            or not np.isfinite(scale).all()
            or not np.allclose(scale, scale.T, atol=1e-12, rtol=0)
            or not np.isfinite(mass)
            or not 0 < mass <= 1
            or (df is not None and (not np.isfinite(df) or df <= 0))
            or any(type(i) is not int for i in order)
            or sorted(order) != list(range(d))
            or knots.ndim != 1
            or len(knots) < 1
            or not np.isfinite(knots).all()
            or np.any((knots <= 0) | (knots >= 1))
            or np.any(np.diff(knots) <= 0)
        ):
            raise ValueError(
                "finite component, complete order and distinct interior knots required"
            )
        self.order, self.knots, self.df = list(order), knots, df
        self.mean = mean[self.order]
        self.chol = np.linalg.cholesky(scale[np.ix_(order, order)])
        self.component_sha256 = sha256(
            json_bytes(dict(mass=float(mass), mean=mean.tolist(), scale=scale.tolist(), df=df))
        )
        self.dimension = d
        k = len(knots) + 1
        self.width = d * k + d * (d - 1) // 2 * k**2

    def uniforms(self, points):
        x = np.asarray(points, float)
        if x.ndim != 2 or x.shape[1] != self.dimension or not np.isfinite(x).all():
            raise ValueError("finite complete points required")
        z = np.linalg.solve(self.chol, (x[:, self.order] - self.mean).T).T
        if self.df is None:
            return ndtr(z)
        squared = np.column_stack([np.zeros(len(z)), np.cumsum(z[:, :-1] ** 2, axis=1)])
        df = self.df + np.arange(self.dimension)
        u = stdtr(df, z / np.sqrt((self.df + squared) / df))
        if not np.isfinite(u).all():
            raise ValueError("conditional uniform transform is not representable")
        return u

    def unit_features(self, uniforms):
        u = np.asarray(uniforms, float)
        if (
            u.ndim != 2
            or u.shape[1] != self.dimension
            or not np.isfinite(u).all()
            or np.any((u < 0) | (u > 1))
        ):
            raise ValueError("finite unit-cube coordinates required")
        one = np.concatenate(
            [
                (u - 0.5)[:, :, None],
                np.maximum(u[:, :, None] - self.knots, 0) - (1 - self.knots) ** 2 / 2,
            ],
            axis=2,
        )
        columns = [one.reshape(len(u), -1)]
        columns.extend(
            (one[:, i, :, None] * one[:, j, None, :]).reshape(len(u), -1)
            for i, j in combinations(range(self.dimension), 2)
        )
        return np.column_stack(columns)

    def features(self, points, logq):
        q = np.asarray(logq, float)
        if q.shape != (len(points),) or not np.isfinite(q).all():
            raise ValueError("full mixture log density must remain finite")
        return self.unit_features(self.uniforms(points))


def fit(part, points, logq, responses, *, order, knots, ridge, entropy):
    if not entropy or any(type(e) is not int or e < 0 for e in entropy):
        raise ValueError("independent fitting entropy required")
    basis = QuantileControls(part, order, knots)
    weights = np.full(len(points), 1 / len(points))
    coefficients, regression = fit_coefficients(basis, points, weights, logq, responses, ridge)
    record = dict(
        component_sha256=basis.component_sha256,
        order=order,
        knots=knots,
        training_entropy=list(entropy),
        training_nodes=len(points),
        points_sha256=array_hash(points),
        logq_sha256=array_hash(logq),
        responses_sha256=array_hash(responses),
        relative_ridge=ridge,
        feature_count=basis.width,
        coefficients=coefficients.tolist(),
        coefficients_sha256=sha256(json_bytes(coefficients.tolist())),
        **regression,
    )
    return basis, coefficients, record


def restore(record, part, *, order, knots, entropy, nodes, ridge, width):
    basis = QuantileControls(part, order, knots)
    expected = dict(
        component_sha256=basis.component_sha256,
        order=order,
        knots=knots,
        training_entropy=list(entropy),
        training_nodes=nodes,
        relative_ridge=ridge,
        feature_count=basis.width,
        coefficients_sha256=sha256(json_bytes(record["coefficients"])),
    )
    coefficients = np.asarray(record["coefficients"], float)
    if (
        any(record.get(k) != v for k, v in expected.items())
        or coefficients.shape != (basis.width, width)
        or not np.isfinite(coefficients).all()
    ):
        raise ValueError("amortized fit identity or coefficients differ")
    validate_svd_evidence(record["control_svd"], (nodes, basis.width))
    return basis, coefficients


def ratio_transform(reference, contrasts, blocks):
    """Freeze own-mass linearization from fitting data, including wrong endpoints."""
    if type(contrasts) is not int or type(blocks) is not int or min(contrasts, blocks) < 1:
        raise ValueError("positive complete contrast and prior dimensions required")
    mean = np.asarray(reference, float)
    stride = 1 + 3 * contrasts
    width = blocks * (stride + contrasts)
    if mean.shape != (width,) or not np.isfinite(mean).all():
        raise ValueError("complete finite fitting reference required")
    matrix = np.zeros((width, width))
    for b in range(blocks):
        m = b * stride
        if mean[m] <= 0:
            raise ValueError("positive own-block fitting mass required")
        matrix[m, m] = 1 / mean[m]
        columns = list(range(m + 1, m + stride)) + list(
            range(blocks * stride + b * contrasts, blocks * stride + (b + 1) * contrasts)
        )
        for j, k in enumerate(columns):
            tolerance = 0.01 if j < contrasts else 0.001
            matrix[k, k] = 1 / (mean[m] * tolerance)
            matrix[m, k] = -mean[k] / (mean[m] ** 2 * tolerance)
    if not np.isfinite(matrix).all():
        raise ValueError("own-mass linearization is not representable")
    return matrix


def variance_terms(baseline, adjustment):
    g, h = np.asarray(baseline, float), np.asarray(adjustment, float)
    if (
        g.ndim != 2
        or len(g) < 2
        or g.shape != h.shape
        or not np.isfinite(g).all()
        or not np.isfinite(h).all()
    ):
        raise ValueError("complete paired finite diagnostic arrays required")
    g, h = g - g.mean(axis=0), h - h.mean(axis=0)
    terms = dict(
        baseline=np.mean(g * g, axis=0),
        adjustment=np.mean(h * h, axis=0),
        minus_twice_covariance=-2 * np.mean(g * h, axis=0),
        residual=np.mean((g - h) ** 2, axis=0),
    )
    if not np.allclose(
        terms["baseline"] + terms["adjustment"] + terms["minus_twice_covariance"],
        terms["residual"],
        rtol=1e-10,
        atol=1e-10,
    ):
        raise ValueError("signed diagnostic variance does not reconcile")
    return {k: v.tolist() for k, v in terms.items()}


def training_floor(basis, points, logq, responses):
    weights = np.full(len(points), 1 / len(points))
    return capacity_diagnostic(basis, points, weights, logq, responses)
