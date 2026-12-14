"""Full physical/mapped density, zero-integral controls and verified training reuse."""

import numpy as np
from scipy.special import gammaincinv, ndtri
from scipy.stats import qmc

from nfl_value.control_variates import FittedControl, METHOD, training_points
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import restore_modes
from nfl_value.protective_mixture import restore_protective_mixture
from nfl_value.replicated_reference import SamplingProposal
from nfl_value.tail_mixture import adapt_stage, reserve_tail
from nfl_value.two_level_reference import sampling_hash
from scripts.family_controls import fit_coefficients, fit_family
from scripts.triangular_transport import array_hash


class LatentProposal(SamplingProposal):
    def components(self, method):
        if method != METHOD:
            raise ValueError("reviewed mixture method required")
        d = self.diagnostics
        return [
            (d["central_mass"], self.mean, self.covariance, None),
            (1 - d["central_mass"], self.mean, self.covariance, d["df"]),
        ]


def latent_proposal(dimension, mass, df):
    if type(dimension) is not int or dimension < 1 or not 0 < mass < 1 or df != 5:
        raise ValueError("positive dimension, protected masses and fixed df required")
    return LatentProposal(
        np.zeros(dimension),
        np.eye(dimension),
        np.zeros(dimension),
        np.eye(dimension),
        dict(kind="fixed-standard-normal-t5-v1", central_mass=mass, df=df),
    )


def reused_map_samples(sampling, initial, plan):
    """No target callback: reconstruct already charged EM density evaluations."""
    restore_protective_mixture(sampling.diagnostics, initial, plan)
    g = sampling.diagnostics["tail_geometry"]
    current, _ = reserve_tail(
        restore_modes(g["mode_geometry"], initial), initial, plan["tail_initial_mass"]
    )
    points, log_weights, bindings = [], [], []
    for k, saved in enumerate(g["stages"]):
        entropy = [*g["entropy"], 20, k]
        x, quadrature = training_points(current, entropy, plan["em_nodes"])
        q = current.logpdf(x, METHOD)
        logp = np.asarray(saved["log_density"], float)
        points.append(x)
        log_weights.append(np.log(quadrature) + logp - q - np.log(len(g["stages"])))
        bindings.append(
            dict(
                entropy=entropy,
                input_sampling_sha256=sampling_hash(current),
                stage_sha256=saved["stage_sha256"],
                points_sha256=array_hash(x),
                quadrature_sha256=array_hash(quadrature),
                logq_sha256=array_hash(q),
                log_density_sha256=array_hash(logp),
            )
        )
        current, reconstructed = adapt_stage(current, initial, logp, entropy, plan)
        if json_bytes(saved) != json_bytes(reconstructed):
            raise ValueError("saved fitting evidence differs")
    if not points:
        raise ValueError("complete EM fitting evidence required")
    x, logw = np.vstack(points), np.concatenate(log_weights)
    return (
        x,
        logw,
        dict(
            source_geometry_sha256=sha256(json_bytes(sampling.diagnostics)),
            stages=bindings,
            nodes=len(x),
            new_target_calls=0,
            previously_charged_density_calls=len(x),
            points_sha256=array_hash(x),
            log_weights_sha256=array_hash(logw),
        ),
    )


def draw_component(part, entropy, count):
    if type(count) is not int or count < 2 or count & (count - 1):
        raise ValueError("complete power-of-two component net required")
    if not entropy or any(type(i) is not int or i < 0 for i in entropy):
        raise ValueError("independent randomization identity required")
    _, mean, covariance, df = part
    d = len(mean)
    rng = np.random.default_rng(np.random.SeedSequence(entropy))
    unit = qmc.Sobol(d=d + 1, scramble=True, bits=52, seed=rng).random_base2(count.bit_length() - 1)
    if np.any((unit <= 0) | (unit >= 1)):
        raise ValueError("non-interior randomized coordinate")
    z = ndtri(unit[:, :d])
    if df is not None:
        z *= np.sqrt(df / (2 * gammaincinv(df / 2, unit[:, d])))[:, None]
    return mean + np.einsum("ij,kj->ik", z, np.linalg.cholesky(covariance), optimize=False)


class ProtectedTransport:
    def __init__(self, physical, latent, mapping, mass):
        if not np.isfinite(mass) or not 0 < mass < 1:
            raise ValueError("positive protected mixture masses required")
        if len(physical.mean) != len(latent.mean) or len(mapping.order) != len(physical.mean):
            raise ValueError("physical and mapped dimensions differ")
        self.physical, self.latent, self.mapping, self.mass = physical, latent, mapping, mass
        self.parts = [*physical.components(METHOD), *latent.components(METHOD)]
        self.physical_count = len(physical.components(METHOD))
        self.masses = [
            part[0] * (mass if j < self.physical_count else 1 - mass)
            for j, part in enumerate(self.parts)
        ]
        if any(v <= 0 for v in self.masses) or not np.isclose(sum(self.masses), 1, atol=1e-14):
            raise ValueError("complete normalized original mixture masses required")

    def state(self):
        return dict(
            kind="physical-plus-mapped-mixture-v1",
            physical_mass=self.mass,
            physical_sampling_sha256=sampling_hash(self.physical),
            latent_sampling_sha256=sampling_hash(self.latent),
            map_state_sha256=sha256(json_bytes(self.mapping.state())),
            mixture_masses=self.masses,
        )

    def log_parts(self, points):
        x = self.mapping.points(points)
        z = self.mapping.inverse(x)
        q0 = self.physical.logpdf(x, METHOD)
        ql = self.latent.logpdf(z, METHOD)
        return z, q0, ql, ql - self.mapping.log_jacobian

    def logpdf(self, points):
        _, q0, _, qt = self.log_parts(points)
        result = np.logaddexp(np.log(self.mass) + q0, np.log1p(-self.mass) + qt)
        if not np.isfinite(result).all():
            raise ValueError("finite full mixture density required")
        return result

    def points(self, entropy, counts):
        if len(counts) != len(self.parts):
            raise ValueError("all physical and mapped strata required")
        nodes = []
        for j, (part, count) in enumerate(zip(self.parts, counts)):
            x = draw_component(part, [*entropy, j], count)
            nodes.append(x if j < self.physical_count else self.mapping.forward(x))
        return np.vstack(nodes)


class CombinedControls:
    def __init__(self, sampling, physical_basis, latent_basis):
        if physical_basis.sampling_sha256 != sampling_hash(
            sampling.physical
        ) or latent_basis.sampling_sha256 != sampling_hash(sampling.latent):
            raise ValueError("control bases belong to different proposals")
        self.sampling, self.physical, self.latent = sampling, physical_basis, latent_basis
        self.sampling_sha256 = sha256(json_bytes(sampling.state()))
        self.width = 1 + physical_basis.width + latent_basis.width

    def features(self, points, logq):
        z, q0, ql, qt = self.sampling.log_parts(points)
        logq = np.asarray(logq, float)
        if logq.shape != q0.shape or not np.allclose(
            logq, self.sampling.logpdf(points), rtol=0, atol=1e-12
        ):
            raise ValueError("full combined density required for controls")
        r0, rt = np.exp(q0 - logq), np.exp(qt - logq)
        h = np.column_stack(
            [
                r0 - 1,
                r0[:, None] * self.physical.features(points, q0),
                rt[:, None] * self.latent.features(z, ql),
            ]
        )
        if not np.isfinite(h).all():
            raise ValueError("nonfinite combined controls")
        return h


def fit_cached(function, sampling, entropy, plan, settings, n, blocks):
    cache = {}

    def capture(x, q):
        if cache:
            raise ValueError("one declared control-training batch required")
        y = np.asarray(function(x, q), float)
        cache.update(points_sha256=array_hash(x), logq_sha256=array_hash(q), responses=y.tolist())
        return y

    fitted = fit_family(
        capture,
        sampling,
        entropy=entropy,
        plan=plan,
        settings=settings,
        contrasts=n,
        blocks=blocks,
        arm="full_family",
    )
    cache.update(entropy=entropy, sampling_sha256=sampling_hash(sampling))
    cached_batch(cache, fitted, sampling, plan)
    return fitted, cache


def cached_batch(cache, fitted, sampling, plan):
    record = fitted.record()
    x, w = training_points(sampling, cache["entropy"], plan["training_nodes"])
    q = sampling.logpdf(x, METHOD)
    y = np.asarray(cache["responses"], float)
    if (
        cache["entropy"] != record["training_entropy"]
        or cache["sampling_sha256"] != sampling_hash(sampling)
        or cache["sampling_sha256"] != record["sampling_sha256"]
        or cache["points_sha256"] != array_hash(x)
        or cache["logq_sha256"] != array_hash(q)
        or y.ndim != 2
        or y.shape[0] != len(x)
        or not np.isfinite(y).all()
        or sha256(y.astype("<f8").tobytes()) != record["responses_sha256"]
        or sha256(x.astype("<f8").tobytes()) != record["points_sha256"]
        or sha256(w.astype("<f8").tobytes()) != record["weights_sha256"]
    ):
        raise ValueError("cached training identity or responses differ")
    return x, w, q, y


def fit_joint(sampling, physical_fit, latent_fit, physical_cache, latent_cache, plan, entropy):
    x0, w0, q0, y0 = cached_batch(physical_cache, physical_fit, sampling.physical, plan)
    zl, wl, ql, yl = cached_batch(latent_cache, latent_fit, sampling.latent, plan)
    xt = sampling.mapping.forward(zl)
    x = np.vstack([x0, xt])
    w = np.r_[sampling.mass * w0, (1 - sampling.mass) * wl]
    q = sampling.logpdf(x)
    ratios = np.exp(np.r_[q0, ql - sampling.mapping.log_jacobian] - q)
    y = np.vstack([y0, yl]) * ratios[:, None]
    basis = CombinedControls(sampling, physical_fit.basis, latent_fit.basis)
    coefficient, regression = fit_coefficients(basis, x, w, q, y, plan["relative_ridge"])
    record = dict(
        kind="reused-batch-combined-controls-v1",
        entropy=entropy,
        sampling_sha256=basis.sampling_sha256,
        feature_count=basis.width,
        reused_rows=len(x),
        new_target_calls=0,
        physical_cache_sha256=sha256(json_bytes(physical_cache)),
        latent_cache_sha256=sha256(json_bytes(latent_cache)),
        points_sha256=array_hash(x),
        weights_sha256=array_hash(w),
        responses_sha256=array_hash(y),
        logq_sha256=array_hash(q),
        coefficients_sha256=sha256(json_bytes(coefficient.tolist())),
        relative_ridge=plan["relative_ridge"],
        **regression,
    )
    return FittedControl(basis, coefficient, record)


def component_integrals(function, sampling, fitted, *, entropy, replicates, counts):
    if type(replicates) is not int or replicates < 2:
        raise ValueError("independent pilot replicates required")
    if fitted.basis.sampling_sha256 != sha256(json_bytes(sampling.state())):
        raise ValueError("combined control belongs to a different proposal")
    plain, controlled = [], []
    for rep in range(replicates):
        x = sampling.points([*entropy, rep], counts)
        q = sampling.logpdf(x)
        y, a = function(x, q), fitted.adjustment(x, q)
        if y.shape != a.shape or not np.isfinite(y).all():
            raise ValueError("complete finite physical responses required")
        starts = np.cumsum([0, *counts])
        plain.append([y[s:e].mean(axis=0) for s, e in zip(starts[:-1], starts[1:])])
        controlled.append([(y - a)[s:e].mean(axis=0) for s, e in zip(starts[:-1], starts[1:])])
    return dict(plain_components=np.asarray(plain), controlled_components=np.asarray(controlled))
