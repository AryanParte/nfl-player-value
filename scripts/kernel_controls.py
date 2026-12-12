"""Response-independent product kernels with analytic component expectations."""

import numpy as np
from scipy.special import erf
from scipy.stats import qmc

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.stable_svd import validate_svd_evidence
from scripts.amortized_controls import (
    QuantileControls,
    array_hash,
    ratio_transform as ratio_transform,
    training_floor as training_floor,
    variance_terms as variance_terms,
)
from scripts.family_controls import fit_coefficients


def require_entropy(entropy):
    if not entropy or any(type(e) is not int or e < 0 for e in entropy):
        raise ValueError("nonnegative independent entropy required")


def centers(entropy, dimension, count):
    require_entropy(entropy)
    if type(count) is not int or count < 1 or count & (count - 1):
        raise ValueError("positive power-of-two center count required")
    rng = np.random.default_rng(np.random.SeedSequence(entropy))
    return qmc.Sobol(dimension, scramble=True, seed=rng).random_base2(count.bit_length() - 1)


class ProductKernels:
    """Each full-interaction Gaussian product is centered by its exact cube integral."""

    def __init__(self, part, order, center_points, bandwidth):
        # Reuse only the already verified conditional transform, not its hinge features.
        self.transform = QuantileControls(part, order, [0.5])
        self.component_sha256 = self.transform.component_sha256
        self.dimension = self.transform.dimension
        self.centers = np.asarray(center_points, float)
        if (
            self.centers.ndim != 2
            or self.centers.shape[1] != self.dimension
            or len(self.centers) < 1
            or not np.isfinite(self.centers).all()
            or np.any((self.centers < 0) | (self.centers > 1))
            or not np.isfinite(bandwidth)
            or bandwidth <= 0
        ):
            raise ValueError("finite complete cube centers and positive bandwidth required")
        self.bandwidth, self.width = float(bandwidth), len(self.centers)
        scale = np.sqrt(2) * self.bandwidth
        self.expectation = np.prod(
            self.bandwidth
            * np.sqrt(np.pi / 2)
            * (erf((1 - self.centers) / scale) + erf(self.centers / scale)),
            axis=1,
        )
        if not np.isfinite(self.expectation).all() or np.any(self.expectation <= 0):
            raise ValueError("kernel expectations are not representable")

    def unit_features(self, uniforms):
        u = np.asarray(uniforms, float)
        if (
            u.ndim != 2
            or u.shape[1] != self.dimension
            or not np.isfinite(u).all()
            or np.any((u < 0) | (u > 1))
        ):
            raise ValueError("finite complete cube coordinates required")
        distance = np.sum(((u[:, None, :] - self.centers) / self.bandwidth) ** 2, axis=2)
        return np.exp(-0.5 * distance) - self.expectation

    def features(self, points, logq):
        q = np.asarray(logq, float)
        if q.shape != (len(points),) or not np.isfinite(q).all():
            raise ValueError("finite full-mixture density required")
        return self.unit_features(self.transform.uniforms(points))


def make_basis(part, order, center_count, bandwidth, center_entropy):
    return ProductKernels(
        part, order, centers(center_entropy, len(part[1]), center_count), bandwidth
    )


def fit(
    part, points, logq, responses, *, order, center_count, bandwidth, center_entropy, ridge, entropy
):
    require_entropy(entropy)
    if len(points) < 2:
        raise ValueError("at least two training points required")
    if list(entropy) == list(center_entropy):
        raise ValueError("fitting and center domains must be separate")
    basis = make_basis(part, order, center_count, bandwidth, center_entropy)
    weights = np.full(len(points), 1 / len(points))
    coefficient, regression = fit_coefficients(basis, points, weights, logq, responses, ridge)
    record = dict(
        component_sha256=basis.component_sha256,
        order=list(order),
        center_count=center_count,
        bandwidth=bandwidth,
        center_entropy=list(center_entropy),
        centers=basis.centers.tolist(),
        centers_sha256=array_hash(basis.centers),
        expectations_sha256=array_hash(basis.expectation),
        training_entropy=list(entropy),
        training_nodes=len(points),
        points_sha256=array_hash(points),
        logq_sha256=array_hash(logq),
        responses_sha256=array_hash(responses),
        relative_ridge=ridge,
        feature_count=basis.width,
        coefficients=coefficient.tolist(),
        coefficients_sha256=sha256(json_bytes(coefficient.tolist())),
        **regression,
    )
    return basis, coefficient, record


def restore(
    record, part, *, order, center_count, bandwidth, center_entropy, entropy, nodes, ridge, width
):
    require_entropy(entropy)
    if list(entropy) == list(center_entropy):
        raise ValueError("fitting and center domains must be separate")
    basis = make_basis(part, order, center_count, bandwidth, center_entropy)
    expected = dict(
        component_sha256=basis.component_sha256,
        order=list(order),
        center_count=center_count,
        bandwidth=bandwidth,
        center_entropy=list(center_entropy),
        centers=basis.centers.tolist(),
        centers_sha256=array_hash(basis.centers),
        expectations_sha256=array_hash(basis.expectation),
        training_entropy=list(entropy),
        training_nodes=nodes,
        relative_ridge=ridge,
        feature_count=basis.width,
        coefficients_sha256=sha256(json_bytes(record["coefficients"])),
    )
    coefficient = np.asarray(record["coefficients"], float)
    if (
        any(record.get(k) != v for k, v in expected.items())
        or coefficient.shape != (basis.width, width)
        or not np.isfinite(coefficient).all()
    ):
        raise ValueError("product-kernel identity or coefficients differ")
    validate_svd_evidence(record["control_svd"], (nodes, basis.width))
    return basis, coefficient
