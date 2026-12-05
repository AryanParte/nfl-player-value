"""Fixed degree-three Gaussian Hermite controls; no evaluation-driven selection."""

from itertools import combinations_with_replacement

import numpy as np

from nfl_value.control_variates import FittedControl, training_points
from nfl_value.endpoint_controls import EndpointControls
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.stable_svd import validate_svd_evidence
from scripts.control_capacity import capacity_diagnostic, ratio_responses, weighted_center
from scripts.family_controls import fit_coefficients, fit_family, layout, restore_family

KIND = "selected8-plus-total-degree-three-hermite-v1"


class CubicControls(EndpointControls):
    """Append Gaussian-kernel/q times every total-degree-three Hermite product."""

    def __init__(self, sampling, directions):
        super().__init__(sampling, directions, stable=True)
        self.endpoint_width = self.width
        self.triples = list(combinations_with_replacement(range(self.dimension), 3))
        self.width += len(self.parts) * len(self.triples)

    def features(self, points, logq):
        base = super().features(points, logq)
        points, logq = np.asarray(points, float), np.asarray(logq, float)
        columns = [base]
        for mean, inverse, normalizer in self.parts:
            z = np.einsum("ij,kj->ik", points - mean, inverse, optimize=False)
            ratio = np.exp(-0.5 * np.sum(z * z, axis=1) - normalizer - logq)
            for i, j, k in self.triples:
                if i == k:
                    h = z[:, i] ** 3 - 3 * z[:, i]
                elif i == j:
                    h = (z[:, i] ** 2 - 1) * z[:, k]
                elif j == k:
                    h = z[:, i] * (z[:, j] ** 2 - 1)
                else:
                    h = z[:, i] * z[:, j] * z[:, k]
                columns.append((ratio * h)[:, None])
        result = np.column_stack(columns)
        if not np.isfinite(result).all():
            raise ValueError("nonfinite cubic controls")
        return result


def fit_all(f, sampling, *, entropy, plan, settings, contrasts, blocks, records, diagnostics):
    """Share training responses; retain the baseline if candidate fitting fails."""
    captured = []

    def remember(x, q):
        y = np.asarray(f(x, q), float)
        captured.append(y)
        return y

    baseline = fit_family(
        remember,
        sampling,
        entropy=entropy,
        plan=plan,
        settings=settings,
        contrasts=contrasts,
        blocks=blocks,
        arm="full_family",
    )
    records["selected8"] = baseline.record()
    if len(captured) != 1:
        raise ValueError("shared fit evaluated its training target more than once")
    x, w = training_points(sampling, entropy, plan["training_nodes"])
    q, y = sampling.logpdf(x, "stabilized-mixture"), captured[0]
    z, masses = ratio_responses(y, w, contrasts, blocks)
    basis = CubicControls(sampling, baseline.basis.directions)
    coef, regression = fit_coefficients(basis, x, w, q, y, plan["relative_ridge"])
    evidence = dict(
        kind=KIND,
        variant="cubic",
        training_entropy=list(entropy),
        sampling_sha256=basis.sampling_sha256,
        training_nodes=len(x),
        points_sha256=sha256(x.astype("<f8").tobytes()),
        responses_sha256=sha256(y.astype("<f8").tobytes()),
        weights_sha256=sha256(w.astype("<f8").tobytes()),
        directions=basis.directions.tolist(),
        triples=[list(t) for t in basis.triples],
        own_training_masses=masses,
        coefficients_sha256=sha256(json_bytes(coef.tolist())),
        relative_ridge=plan["relative_ridge"],
        feature_count=basis.width,
        **regression,
    )
    candidate = FittedControl(basis, coef, evidence)
    records["cubic"] = candidate.record()
    fitted = {"selected8": baseline, "cubic": candidate}
    for variant, fit in fitted.items():
        diagnostics[variant] = capacity_diagnostic(fit.basis, x, w, q, z)
        transformed = []
        tolerance = np.array([0.01] * contrasts + [0.001] * (2 * contrasts))
        for entry, mass in zip(layout(contrasts, blocks), masses):
            j = entry["mass"]
            ratio = (w @ y[:, j + 1 : j + 1 + 3 * contrasts]) / mass
            transformed.append(
                (
                    fit.coefficients[:, j + 1 : j + 1 + 3 * contrasts]
                    - fit.coefficients[:, j, None] * ratio
                )
                / (mass * tolerance)
            )
        residual = weighted_center(z - fit.basis.features(x, q) @ np.column_stack(transformed), w)
        diagnostics[variant]["regularized_response_residual_energy"] = np.sum(
            residual**2, axis=0
        ).tolist()
    return fitted


def validate_fits(records, sampling, *, entropy, plan, settings, contrasts, blocks, width):
    """Restore identities and known zero-integral basis; replay refits coefficients."""
    if set(records) != {"selected8", "cubic"} or settings["variants"] != ["selected8", "cubic"]:
        raise ValueError("complete paired cubic fit family required")
    base, r = records["selected8"], records["cubic"]
    restored = restore_family(
        base,
        sampling,
        entropy=entropy,
        plan=plan,
        settings=settings,
        contrasts=contrasts,
        blocks=blocks,
        width=width,
    )
    basis = CubicControls(sampling, restored.basis.directions)
    coef = np.asarray(r["coefficients"], float)
    matched = (
        "training_entropy",
        "training_nodes",
        "sampling_sha256",
        "points_sha256",
        "weights_sha256",
        "responses_sha256",
        "relative_ridge",
    )
    if (
        r["kind"] != KIND
        or r["variant"] != "cubic"
        or any(r[k] != base[k] for k in matched)
        or r["directions"] != basis.directions.tolist()
        or r["triples"] != [list(t) for t in basis.triples]
        or coef.shape != (basis.width, width)
        or not np.isfinite(coef).all()
        or r["feature_count"] != basis.width
        or r["coefficients_sha256"] != sha256(json_bytes(r["coefficients"]))
    ):
        raise ValueError("cubic basis, training identity or coefficients differ")
    validate_svd_evidence(r["control_svd"], (plan["training_nodes"], basis.width))
    masses = np.asarray(r["own_training_masses"], float)
    if masses.shape != (blocks,) or not np.isfinite(masses).all() or np.any(masses <= 0):
        raise ValueError("invalid cubic own-block training masses")
