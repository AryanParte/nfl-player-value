"""Training-only capacity probes; unchanged analytic control and ridge kernels."""

from time import perf_counter

import numpy as np

from nfl_value.control_variates import FittedControl, GaussianControls, training_points
from nfl_value.endpoint_controls import EndpointControls
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.stable_svd import control_svd, validate_svd_evidence
from scripts.family_controls import fit_coefficients, fit_family, layout, restore_family


def weighted_center(values, weights):
    a, w = np.asarray(values, float), np.asarray(weights, float)
    if (
        a.ndim != 2
        or min(a.shape) < 1
        or w.shape != (len(a),)
        or not np.isfinite(a).all()
        or not np.isfinite(w).all()
        or np.any(w <= 0)
        or not np.isclose(w.sum(), 1, atol=1e-14, rtol=0)
    ):
        raise ValueError("finite complete matrix and normalized positive weights required")
    d = a - a[0]
    return np.sqrt(w)[:, None] * (d - w @ d)


def span(design):
    """Numerical column span, with the declared LAPACK-sized rank threshold."""
    design = np.asarray(design, float)
    scale = np.linalg.norm(design, axis=0)
    scaled = design / np.where(scale > 0, scale, 1)
    u, s, _, evidence = control_svd(scaled)
    cutoff = max(design.shape) * np.finfo(float).eps * s[0]
    rank = int(np.sum(s > cutoff))
    return u[:, :rank], dict(
        rank=rank, threshold=float(cutoff), singular_values=s.tolist(), control_svd=evidence
    )


def remove_span(values, vectors):
    result = values.copy()
    for _ in range(2):
        result -= vectors @ (vectors.T @ result)
    return result


def ratio_responses(responses, weights, contrasts, blocks):
    """Delta-method training targets; no exact answers or evaluation inputs."""
    y, w = np.asarray(responses, float), np.asarray(weights, float)
    weighted_center(y, w)  # Validate even columns outside the selection family.
    if y.shape[1] < blocks * (1 + 3 * contrasts):
        raise ValueError("complete positional response family required")
    result, masses = [], []
    tol = np.array([0.01] * contrasts + [0.001] * (2 * contrasts))
    for entry in layout(contrasts, blocks):
        j = entry["mass"]
        mass = float(w @ y[:, j])
        if not np.isfinite(mass) or mass <= 0:
            raise ValueError("positive finite own-block training mass required")
        num = y[:, j + 1 : j + 1 + 3 * contrasts]
        ratio = (w @ num) / mass
        result.append((num - y[:, j, None] * ratio) / (mass * tol))
        masses.append(mass)
    z = np.column_stack(result)
    if not np.isfinite(z).all():
        raise ValueError("nonfinite normalized training responses")
    return z, masses


def greedy_response(features, responses, count, relative_norm):
    """Greedy least-squares response reduction on already residualized columns."""
    h, r = np.asarray(features, float).copy(), np.asarray(responses, float).copy()
    if (
        h.ndim != 2
        or r.ndim != 2
        or min(h.shape) < 1
        or min(r.shape) < 1
        or len(h) != len(r)
        or not np.isfinite(h).all()
        or not np.isfinite(r).all()
        or type(count) is not int
        or count < 1
        or not 0 < relative_norm < 1
    ):
        raise ValueError("finite residualized features, responses and fixed selection required")
    initial = float(np.linalg.norm(h, axis=0).max())
    indices, gains, norms = [], [], []
    for _ in range(min(count, h.shape[1])):
        norm = np.linalg.norm(h, axis=0)
        valid = norm > relative_norm * initial
        valid[indices] = False
        scores = np.full(h.shape[1], -1.0)
        scores[valid] = np.sum((h[:, valid].T @ r) ** 2, axis=1) / norm[valid] ** 2
        j = int(np.argmax(scores))
        if scores[j] <= 0:
            break
        q = h[:, j] / norm[j]
        indices.append(j)
        gains.append(float(scores[j]))
        norms.append(float(norm[j]))
        for _ in range(2):
            h -= q[:, None] * (q @ h)
            r -= q[:, None] * (q @ r)
        h[:, indices] = 0
    return dict(
        indices=indices,
        gains=gains,
        residual_norms=norms,
        initial_maximum_norm=initial,
        residual_energy=np.sum(r**2, axis=0).tolist(),
    )


def response_basis(sampling, directions, x, w, logq, z, settings):
    pool = EndpointControls(sampling, directions, stable=True)
    polynomial = GaussianControls(sampling)
    features = pool.features(x, logq)
    vectors, projection = span(weighted_center(features[:, : polynomial.width], w))
    r = remove_span(weighted_center(z, w), vectors)
    selected, selections = [], []
    slots, candidates = settings["controls_per_component"], pool.directions.shape[1]
    for j in range(len(pool.parts)):
        start = polynomial.width + j * candidates
        h = remove_span(weighted_center(features[:, start : start + candidates], w), vectors)
        selection = greedy_response(h, r, slots, settings["selection_relative_norm"])
        chosen = np.zeros((slots, pool.dimension + 1))
        chosen[: len(selection["indices"])] = pool.directions[j, selection["indices"]]
        selected.append(chosen)
        selections.append(selection)
    return EndpointControls(sampling, selected, stable=True), dict(
        selections=selections,
        polynomial_projection=projection,
        polynomial_response_residual_energy=np.sum(r**2, axis=0).tolist(),
    )


def capacity_diagnostic(basis, x, w, logq, z):
    """Unregularized training projection, never an evaluation or admission gate."""
    h, r = weighted_center(basis.features(x, logq), w), weighted_center(z, w)
    vectors, evidence = span(h)
    residual = remove_span(r, vectors)
    return dict(
        projection=evidence,
        response_energy=np.sum(r**2, axis=0).tolist(),
        projection_residual_energy=np.sum(residual**2, axis=0).tolist(),
    )


def fit_all(f, sampling, *, entropy, plan, settings, contrasts, blocks, records, diagnostics):
    """One target evaluation; retain completed fits if any later stage fails."""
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
    directions = baseline.diagnostics["family_basis"]["pool_directions"]
    fitted = {"selected8": baseline}
    for variant in ("full_pool", "response8"):
        if variant == "full_pool":
            basis, selection = EndpointControls(sampling, directions, stable=True), None
        else:
            basis, selection = response_basis(sampling, directions, x, w, q, z, settings)
        coef, regression = fit_coefficients(basis, x, w, q, y, plan["relative_ridge"])
        evidence = dict(
            kind="paired-capacity-fit-v1",
            variant=variant,
            training_entropy=list(entropy),
            sampling_sha256=basis.sampling_sha256,
            training_nodes=len(x),
            points_sha256=sha256(x.astype("<f8").tobytes()),
            responses_sha256=sha256(y.astype("<f8").tobytes()),
            weights_sha256=sha256(w.astype("<f8").tobytes()),
            directions=basis.directions.tolist(),
            selection=selection,
            own_training_masses=masses,
            coefficients_sha256=sha256(json_bytes(coef.tolist())),
            relative_ridge=plan["relative_ridge"],
            feature_count=basis.width,
            **regression,
        )
        fitted[variant] = FittedControl(basis, coef, evidence)
        records[variant] = fitted[variant].record()
    for variant, fit in fitted.items():
        diagnostics[variant] = capacity_diagnostic(fit.basis, x, w, q, z)
        # Apply the same own-mass delta transformation to fitted coefficients.
        # Raw numerator RMS alone misses its covariance with the normalizer.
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
    """Verify identity/shapes of saved fits; exact replay independently refits them."""
    if set(records) != set(settings["variants"]):
        raise ValueError("complete paired fit family required")
    base = records["selected8"]
    restore_family(
        base,
        sampling,
        entropy=entropy,
        plan=plan,
        settings=settings,
        contrasts=contrasts,
        blocks=blocks,
        width=width,
    )
    pool = np.asarray(base["family_basis"]["pool_directions"])
    for variant in ("full_pool", "response8"):
        r = records[variant]
        basis = EndpointControls(sampling, r["directions"], stable=True)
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
            r["kind"] != "paired-capacity-fit-v1"
            or r["variant"] != variant
            or any(r[k] != base[k] for k in matched)
            or coef.shape != (basis.width, width)
            or not np.isfinite(coef).all()
            or r["feature_count"] != basis.width
            or r["coefficients_sha256"] != sha256(json_bytes(r["coefficients"]))
        ):
            raise ValueError("paired training identity or coefficients differ")
        validate_svd_evidence(r["control_svd"], (plan["training_nodes"], basis.width))
        masses = np.asarray(r["own_training_masses"], float)
        if masses.shape != (blocks,) or not np.isfinite(masses).all() or np.any(masses <= 0):
            raise ValueError("invalid saved own-block training masses")
        if variant == "full_pool":
            if r["directions"] != pool.tolist() or r["selection"] is not None:
                raise ValueError("full pool lost a direction")
        else:
            wanted = np.zeros((len(pool), settings["controls_per_component"], pool.shape[2]))
            selections = r["selection"]["selections"]
            if len(selections) != len(pool):
                raise ValueError("selection lacks a component")
            for j, entry in enumerate(selections):
                chosen = entry["indices"]
                if (
                    len(chosen) > wanted.shape[1]
                    or len(set(chosen)) != len(chosen)
                    or any(type(i) is not int or not 0 <= i < pool.shape[1] for i in chosen)
                ):
                    raise ValueError("invalid response selection identity")
                wanted[j, : len(chosen)] = pool[j, chosen]
            if r["directions"] != wanted.tolist():
                raise ValueError("response directions do not match pool membership")


class PairedControls:
    def __init__(self, fitted, variants):
        self.fitted = [fitted[v] for v in variants]
        self.variants = variants
        self.feature_seconds = {v: 0.0 for v in variants}
        self.basis = self.fitted[0].basis
        if any(f.basis.sampling_sha256 != self.basis.sampling_sha256 for f in self.fitted):
            raise ValueError("paired proposals differ")

    def adjustment(self, x, q):
        columns = []
        for variant, fitted in zip(self.variants, self.fitted):
            started = perf_counter()
            columns.append(fitted.adjustment(x, q))
            self.feature_seconds[variant] += perf_counter() - started
        return np.column_stack(columns)
