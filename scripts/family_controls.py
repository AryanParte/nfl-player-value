"""Independent full-family endpoint selection; the historical kernel stays fixed."""

import numpy as np

from nfl_value.cdf_increment import centered_probit
from nfl_value.control_variates import FittedControl, fit_control, training_points
from nfl_value.endpoint_controls import EndpointControls, fit_endpoint_basis
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.stable_svd import control_svd, validate_svd_evidence
from nfl_value.two_level_reference import sampling_hash


def layout(contrasts, blocks):
    if any(type(x) is not int or x < 1 for x in (contrasts, blocks)):
        raise ValueError("positive complete contrast and prior dimensions required")
    width = 1 + 3 * contrasts
    return [
        dict(mass=b * width, cdf=list(range(b * width + 1 + contrasts, (b + 1) * width)))
        for b in range(blocks)
    ]


def anchors(contrasts):
    if type(contrasts) is not int or contrasts < 2:
        raise ValueError("two fixed comparator anchors required")
    return [1 + contrasts, 2 + contrasts, 1 + 2 * contrasts, 2 + 2 * contrasts]


def select_columns(features, weights, count, relative_norm):
    """Fixed rank-revealing selection; neither truth nor evaluation is an input."""
    h, w = np.asarray(features, float), np.asarray(weights, float)
    if (
        h.ndim != 2
        or min(h.shape) < 1
        or w.shape != (h.shape[0],)
        or not np.isfinite(h).all()
        or not np.isfinite(w).all()
        or np.any(w <= 0)
        or not np.isclose(w.sum(), 1, rtol=0, atol=1e-14)
        or type(count) is not int
        or count < 1
        or not np.isfinite(relative_norm)
        or not 0 < relative_norm < 1
    ):
        raise ValueError("finite weighted feature pool and fixed selection policy required")
    # Subtract a fixed row first so exactly constant columns remain exact zero;
    # direct subtraction of a rounded weighted mean can invent a tiny direction.
    deviation = h - h[0]
    residual = np.sqrt(w)[:, None] * (deviation - w @ deviation)
    initial = float(np.max(np.linalg.norm(residual, axis=0)))
    selected, norms = [], []
    for _ in range(min(count, h.shape[1])):
        scores = np.linalg.norm(residual, axis=0)
        scores[selected] = -1
        index = int(np.argmax(scores))
        norm = float(scores[index])
        if norm <= relative_norm * initial:
            break
        direction = residual[:, index] / norm
        selected.append(index)
        norms.append(norm)
        for _ in range(2):
            residual -= direction[:, None] * (direction @ residual)
        residual[:, selected] = 0
    return dict(indices=selected, residual_norms=norms, initial_maximum_norm=initial)


def choose_basis(sampling, directions, points, weights, logq, settings):
    pool = EndpointControls(sampling, directions, stable=True)
    chosen, selections = [], []
    count = settings["controls_per_component"]
    for j, (mean, inverse, normalizer) in enumerate(pool.parts):
        z = np.einsum("ij,kj->ik", points - mean, inverse, optimize=False)
        ratio = np.exp(-0.5 * np.sum(z * z, axis=1) - normalizer - logq)
        h = ratio[:, None] * centered_probit(pool.directions[j, :, 0], pool.directions[j, :, 1:], z)
        selection = select_columns(h, weights, count, settings["selection_relative_norm"])
        selected = np.zeros((count, pool.dimension + 1))
        selected[: len(selection["indices"])] = pool.directions[j, selection["indices"]]
        chosen.append(selected)
        selections.append(selection)
    return EndpointControls(sampling, chosen, stable=True), selections


def fit_coefficients(basis, points, weights, logq, responses, ridge):
    """Same scaled centered ridge objective as the existing kernel's point fit."""
    if not np.isfinite(ridge) or ridge <= 0:
        raise ValueError("positive fixed relative ridge required")
    h, y = basis.features(points, logq), np.asarray(responses, float)
    if y.ndim != 2 or y.shape[0] != len(points) or not np.isfinite(y).all():
        raise ValueError("complete finite training responses required")
    hc, yc = h - weights @ h, y - weights @ y
    scales = np.sqrt(weights @ (hc * hc))
    scales = np.where(scales > 0, scales, 1)
    design = np.sqrt(weights)[:, None] * hc / scales
    u, s, vt, evidence = control_svd(design)
    penalty = ridge * s[0] ** 2
    factor = np.divide(s, s * s + penalty, out=np.zeros_like(s), where=s * s + penalty > 0)
    coefficient = vt.T @ (factor[:, None] * (u.T @ (np.sqrt(weights)[:, None] * yc)))
    coefficient /= scales[:, None]
    residual = yc - hc @ coefficient
    if not np.isfinite(coefficient).all() or not np.isfinite(residual).all():
        raise ValueError("nonfinite full-family point fit")
    return coefficient, dict(
        control_svd=evidence,
        singular_values=s.tolist(),
        training_residual_rms=np.sqrt(weights @ residual**2).tolist(),
        training_response_rms=np.sqrt(weights @ yc**2).tolist(),
    )


def fit_family(f, sampling, *, entropy, plan, settings, contrasts, blocks, arm):
    mapping = layout(contrasts, blocks)
    endpoint = {**plan["endpoint_control"], "columns": anchors(contrasts)}
    if arm == "anchors":
        return fit_control(
            f,
            sampling,
            entropy=entropy,
            nodes=plan["training_nodes"],
            relative_ridge=plan["relative_ridge"],
            endpoint_settings=endpoint,
            svd_policy=plan["control_svd_policy"],
        )
    if arm != "full_family":
        raise ValueError("unknown full-family comparison arm")
    points, weights = training_points(sampling, entropy, plan["training_nodes"])
    logq = sampling.logpdf(points, "stabilized-mixture")
    y = np.asarray(f(points, logq), float)
    if (
        y.ndim != 2
        or y.shape[0] != len(points)
        or y.shape[1] < blocks * (1 + 3 * contrasts)
        or not np.isfinite(y).all()
    ):
        raise ValueError("complete finite declared functional family required")
    pools, records, identities = [], [], []
    for block, columns in enumerate(mapping):
        selected_y = y[:, [columns["mass"], *columns["cdf"]]]
        block_settings = {**endpoint, "columns": list(range(1, 1 + 2 * contrasts))}
        basis, record = fit_endpoint_basis(
            sampling, points, weights, logq, selected_y, block_settings
        )
        pools.append(basis.directions)
        records.append(record)
        identities.extend([[block, column] for column in columns["cdf"]])
    pool = np.concatenate(pools, axis=1)
    basis, selections = choose_basis(sampling, pool, points, weights, logq, settings)
    coefficients, regression = fit_coefficients(
        basis, points, weights, logq, y, plan["relative_ridge"]
    )
    evidence = dict(
        mapping=mapping,
        identities=identities,
        pool_directions=pool.tolist(),
        block_fits=records,
        selections=selections,
        selected_directions=basis.directions.tolist(),
        centers=basis.centers.tolist(),
        controls_per_component=settings["controls_per_component"],
        selection_relative_norm=settings["selection_relative_norm"],
    )
    record = dict(
        kind="full-family-affine-probit-layout-v1",
        training_entropy=list(entropy),
        training_nodes=plan["training_nodes"],
        sampling_sha256=sampling_hash(sampling),
        points_sha256=sha256(points.astype("<f8").tobytes()),
        weights_sha256=sha256(weights.astype("<f8").tobytes()),
        responses_sha256=sha256(y.astype("<f8").tobytes()),
        coefficients_sha256=sha256(json_bytes(coefficients.tolist())),
        feature_count=basis.width,
        relative_ridge=plan["relative_ridge"],
        family_basis=evidence,
        family_basis_sha256=sha256(json_bytes(evidence)),
        **regression,
    )
    return FittedControl(basis, coefficients, record)


def restore_family(record, sampling, *, entropy, plan, settings, contrasts, blocks, width):
    """Reconstruct the selected basis from the complete saved training pool."""
    points, weights = training_points(sampling, entropy, plan["training_nodes"])
    logq = sampling.logpdf(points, "stabilized-mixture")
    e = record["family_basis"]
    mapping = layout(contrasts, blocks)
    identities = [[b, col] for b, m in enumerate(mapping) for col in m["cdf"]]
    if (
        record["kind"] != "full-family-affine-probit-layout-v1"
        or e["mapping"] != mapping
        or e["identities"] != identities
        or e["controls_per_component"] != settings["controls_per_component"]
        or e["selection_relative_norm"] != settings["selection_relative_norm"]
        or record["family_basis_sha256"] != sha256(json_bytes(e))
        or len(e["block_fits"]) != blocks
    ):
        raise ValueError("full-family membership or policy differs")
    pools = []
    for evidence in e["block_fits"]:
        block = evidence["endpoint_basis"]
        if evidence["endpoint_basis_sha256"] != sha256(json_bytes(block)) or block["settings"] != {
            **plan["endpoint_control"],
            "columns": list(range(1, 1 + 2 * contrasts)),
        }:
            raise ValueError("own-mass endpoint fit differs")
        pools.append(np.asarray(block["directions"], float))
    if json_bytes(np.concatenate(pools, axis=1).tolist()) != json_bytes(e["pool_directions"]):
        raise ValueError("full-family pool lost a prior block")
    basis, selections = choose_basis(
        sampling, e["pool_directions"], points, weights, logq, settings
    )
    coefficients = np.asarray(record["coefficients"], float)
    expected = dict(
        training_entropy=list(entropy),
        training_nodes=plan["training_nodes"],
        sampling_sha256=sampling_hash(sampling),
        points_sha256=sha256(points.astype("<f8").tobytes()),
        weights_sha256=sha256(weights.astype("<f8").tobytes()),
        coefficients_sha256=sha256(json_bytes(record["coefficients"])),
        feature_count=basis.width,
        relative_ridge=plan["relative_ridge"],
    )
    if (
        any(record[k] != v for k, v in expected.items())
        or coefficients.shape != (basis.width, width)
        or not np.isfinite(coefficients).all()
        or json_bytes(selections) != json_bytes(e["selections"])
        or basis.directions.tolist() != e["selected_directions"]
        or basis.centers.tolist() != e["centers"]
    ):
        raise ValueError("selected basis or point fit does not reconstruct")
    validate_svd_evidence(record["control_svd"], (len(points), basis.width))
    return FittedControl(
        basis, coefficients, {k: v for k, v in record.items() if k != "coefficients"}
    )
