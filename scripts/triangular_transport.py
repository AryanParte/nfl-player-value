"""A training-only triangular location map with an explicit inverse and Jacobian."""

import numpy as np
from scipy.special import logsumexp

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.stable_svd import control_svd


def array_hash(value):
    return sha256(json_bytes(np.asarray(value).tolist()))


def features(previous):
    x = np.asarray(previous, float)
    if x.ndim != 2 or not np.isfinite(x).all():
        raise ValueError("finite previous coordinates required")
    bounded = np.tanh(x)
    terms = [np.ones(len(x)), *x.T, *bounded.T]
    terms.extend(bounded[:, i] * bounded[:, j] for i in range(x.shape[1]) for j in range(i + 1))
    return np.column_stack(terms)


def normalized_weights(log_weights):
    logw = np.asarray(log_weights, float)
    if (
        logw.ndim != 1
        or np.isnan(logw).any()
        or np.isposinf(logw).any()
        or not np.isfinite(logw).any()
    ):
        raise ValueError("finite positive total importance weight required")
    return np.exp(logw - logsumexp(logw))


class TriangularMap:
    def __init__(self, order, mean, scale, coefficients, residual_scale):
        d = len(order)
        if d < 1 or any(type(i) is not int for i in order) or sorted(order) != list(range(d)):
            raise ValueError("complete coordinate permutation required")
        self.order = list(order)
        self.mean, self.scale, self.residual_scale = map(
            lambda v: np.asarray(v, float), (mean, scale, residual_scale)
        )
        self.coefficients = [np.asarray(c, float) for c in coefficients]
        if (
            any(
                v.shape != (d,) or not np.isfinite(v).all()
                for v in (self.mean, self.scale, self.residual_scale)
            )
            or np.any(self.scale <= 0)
            or np.any(self.residual_scale <= 0)
            or len(self.coefficients) != d
            or any(
                c.shape != (1 + 2 * j + j * (j + 1) // 2,) or not np.isfinite(c).all()
                for j, c in enumerate(self.coefficients)
            )
        ):
            raise ValueError("finite triangular coefficients and positive scales required")
        self.log_jacobian = float(np.log(self.scale).sum() + np.log(self.residual_scale).sum())
        if not np.isfinite(self.log_jacobian):
            raise ValueError("unrepresentable Jacobian")

    def points(self, value):
        points = np.atleast_2d(np.asarray(value, float))
        if points.shape[1] != len(self.order) or not np.isfinite(points).all():
            raise ValueError("finite complete coordinates required")
        return points

    def forward(self, latent):
        z = self.points(latent)
        u = np.empty_like(z)
        for j, coefficient in enumerate(self.coefficients):
            u[:, j] = features(u[:, :j]) @ coefficient + self.residual_scale[j] * z[:, j]
        result = np.empty_like(u)
        result[:, self.order] = self.mean + self.scale * u
        return self.points(result)

    def inverse(self, physical):
        u = (self.points(physical)[:, self.order] - self.mean) / self.scale
        result = np.column_stack(
            [
                (u[:, j] - features(u[:, :j]) @ coefficient) / self.residual_scale[j]
                for j, coefficient in enumerate(self.coefficients)
            ]
        )
        return self.points(result)

    def state(self):
        return dict(
            order=self.order,
            mean=self.mean.tolist(),
            scale=self.scale.tolist(),
            coefficients=[c.tolist() for c in self.coefficients],
            residual_scale=self.residual_scale.tolist(),
        )


def fit(points, log_weights, *, order, ridge, entropy):
    x = np.asarray(points, float)
    w = normalized_weights(log_weights)
    if (
        x.ndim != 2
        or len(x) < 2
        or x.shape != (len(w), len(order))
        or not np.isfinite(x).all()
        or sorted(order) != list(range(x.shape[1]))
        or any(type(i) is not int for i in order)
        or not np.isfinite(ridge)
        or ridge <= 0
        or not entropy
        or any(type(i) is not int or i < 0 for i in entropy)
    ):
        raise ValueError(
            "complete training points, independent entropy and positive ridge required"
        )
    ordered = x[:, order]
    mean = w @ ordered
    centered = ordered - mean
    scale = np.sqrt(w @ (centered * centered))
    if not np.isfinite(scale).all() or np.any(scale <= 0):
        raise ValueError("positive representable training scales required")
    u = centered / scale
    coefficients, residual_scales, regressions = [], [], []
    for j in range(x.shape[1]):
        h, y = features(u[:, :j]), u[:, j]
        hmean, ymean = w @ h, float(w @ y)
        if j:
            hc, yc = h[:, 1:] - hmean[1:], y - ymean
            scales = np.sqrt(w @ (hc * hc))
            scales = np.where(scales > 0, scales, 1)
            design = np.sqrt(w)[:, None] * hc / scales
            left, singular, right, evidence = control_svd(design)
            penalty = ridge * singular[0] ** 2
            gain = np.divide(
                singular,
                singular**2 + penalty,
                out=np.zeros_like(singular),
                where=singular**2 + penalty > 0,
            )
            beta = (right.T @ (gain * (left.T @ (np.sqrt(w) * yc)))) / scales
            coefficient = np.r_[ymean - hmean[1:] @ beta, beta]
            regressions.append(evidence)
        else:
            coefficient = np.array([ymean])
            regressions.append(None)
        residual = y - h @ coefficient
        coefficients.append(coefficient)
        residual_scales.append(float(np.sqrt(w @ (residual * residual))))
    mapping = TriangularMap(order, mean, scale, coefficients, residual_scales)
    state = mapping.state()
    record = dict(
        state=state,
        state_sha256=sha256(json_bytes(state)),
        entropy=list(entropy),
        nodes=len(x),
        points_sha256=array_hash(x),
        weights_sha256=array_hash(w),
        ridge=ridge,
        effective_sample_size=float(1 / (w @ w)),
        maximum_weight=float(w.max()),
        positive_weights=int(np.count_nonzero(w)),
        regressions=regressions,
    )
    return mapping, record


def restore(record, *, order, ridge, entropy, nodes):
    state = record["state"]
    if (
        record["state_sha256"] != sha256(json_bytes(state))
        or state["order"] != order
        or record["ridge"] != ridge
        or record["entropy"] != entropy
        or record["nodes"] != nodes
    ):
        raise ValueError("saved map identity differs")
    return TriangularMap(**state)


def pullback_density(log_density, mapping):
    def evaluate(latent):
        return np.asarray(log_density(mapping.forward(latent))) + mapping.log_jacobian

    return evaluate


def pullback_integrand(function, mapping):
    def evaluate(latent, latent_logq):
        return function(mapping.forward(latent), np.asarray(latent_logq) - mapping.log_jacobian)

    return evaluate
