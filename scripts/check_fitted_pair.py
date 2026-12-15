"""Cross-check actual fitted responses and measure conditional comparison noise."""

import json
from pathlib import Path
import socket

import numpy as np
from scipy.special import logsumexp
from scipy.stats import multivariate_normal, multivariate_t

from nfl_value.control_variates import METHOD
from nfl_value.ingestion import sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import forbid_network
from scripts import fitted_paired_loss as paired, training_selection_study as parent
from scripts.protected_transport import draw_component

CONFIG = "config/paired-fitted-checks-v1.json"
CONFIG_SHA = "68b79c230ff50e6b472fbdeffb6c12c718c299faa4c1b34bbc23f5a8751170c6"


def density(points, components):
    values = []
    for mass, mean, cov, df in components:
        logp = (
            multivariate_normal.logpdf(points, mean, cov)
            if df is None
            else multivariate_t.logpdf(points, mean, cov, df)
        )
        values.append(np.log(mass) + logp)
    return logsumexp(values, axis=0)


def direct(function, models, reference, entropy, n, name):
    """Re-evaluate every slot, including duplicates, without the shared response code."""
    physical, base = models["baseline"]
    mixture, joint = models["candidate"]
    original = physical.components(METHOD)
    parts = original if name == "baseline" else mixture.parts
    rows = []
    for j, part in enumerate(parts):
        slot = 3 if j == 7 else (j - 1 if j > 7 else j)
        batch = draw_component(part, [*entropy, slot], n)
        rows.append(batch if j < 8 else mixture.mapping.forward(batch))
    x = np.vstack(rows)
    q0 = density(x, original)
    h = base.basis.features(x, q0)
    if name == "baseline":
        q = q0
        adj = h @ base.coefficients
    else:
        mapping = mixture.mapping
        z = mapping.inverse(x)
        ql = density(z, mixture.latent.components(METHOD))
        qt = ql - np.log(np.prod(mapping.scale * mapping.residual_scale))
        q = np.logaddexp(q0, qt) - np.log(2)
        r = np.exp(q0 - q)[:, None]
        s = np.exp(qt - q)[:, None]
        latent = joint.basis.latent.features(z, ql)
        c = joint.coefficients
        k = 1 + h.shape[1]
        adj = (r - 1) * c[0] + r * (h @ c[1:k]) + s * (latent @ c[k:])
    values = function(x, q) - adj
    # Use scalar quotient derivatives independently of the matrix implementation.
    result = np.empty_like(values)
    for prior in range(3):
        m = prior * 25
        result[:, m] = values[:, m] / reference[m]
        for j in [*range(m + 1, m + 25), *range(75 + 8 * prior, 83 + 8 * prior)]:
            tol = 0.01 if m < j <= m + 8 else 0.001
            result[:, j] = (values[:, j] - values[:, m] * reference[j] / reference[m]) / (
                reference[m] * tol
            )
    return result.reshape(len(parts), n, 99)


def check(actual, expected):
    if not np.isfinite([actual, expected]).all():
        raise ValueError("nonfinite comparison")
    np.testing.assert_allclose(actual, expected, rtol=1e-9, atol=1e-8)
    return float(np.max(np.abs(actual - expected)))


def covariance(samples):
    a, b = np.asarray(samples, float).T
    cov = float(np.cov(a, b, ddof=1)[0, 1])
    separate = float(a.var(ddof=1) + b.var(ddof=1))
    together = float((b - a).var(ddof=1))
    check(np.array(together), np.array(separate - 2 * cov))
    return dict(covariance=cov, independent_variance=separate, paired_variance=together)


def compare(case, train, p, plan, settings):
    models = parent.representations(train, case[1], p, plan)
    reference = train["training_reference"]
    work = Work(p)
    work.charge("fit_with_diagnostics", train["work"]["total"])
    n = settings["nodes"]
    samples = []
    deviation = [0.0, 0.0]

    def coarse(x, q):
        work.charge(stage, len(x))
        return (
            case[-1](x, q) * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
        )

    for pair in range(settings["pairs"]):
        entropy = [plan["base_seed"], 4, train["target"], pair]
        stage = "shared"
        nets, _ = paired.responses(coarse, models, reference, entropy, n)
        stage = "direct"
        totals = []
        for name in paired.ARMS:
            arm = train["arms"][name]
            counts, masses = arm["allocation"]["counts"], arm["mixture_masses"]
            actual = paired.weighted_losses(nets[name], masses, counts, p)
            a, b = [direct(coarse, models, reference, [*entropy, k], n, name) for k in range(2)]
            deviation[0] = max(deviation[0], check(nets[name], np.stack([a, b])))
            var = (a**2 + b**2).mean(axis=1) / 2 - a.mean(axis=1) * b.mean(axis=1)
            expected = np.stack(
                [v * m * m / c for v, m, c in zip(var, masses, counts, strict=True)]
            )
            deviation[1] = max(deviation[1], check(actual, expected))
            totals.append(float(actual.sum()))
        if (
            work.counts["shared"] != (pair + 1) * 18 * n
            or work.counts["direct"] != (pair + 1) * 36 * n
        ):
            raise ValueError("shared or direct target charge mismatch")
        samples.append(totals)
    return dict(
        losses=samples,
        noise=covariance(samples),
        max_residual_error=deviation[0],
        max_weighted_error=deviation[1],
        charges=work.record(),
    )


def run():
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    if sha256(Path(CONFIG).read_bytes()) != CONFIG_SHA:
        raise ValueError("fitted checks differ from the predeclared cases")
    settings = json.loads(Path(CONFIG).read_bytes())
    original, protected, _ = parent.plans()
    plan = {**protected, "base_seed": settings["base_seed"]}
    family = json.loads(Path(original["family_plan"]).read_bytes())
    rules = parent.family_study.require_plan(family)
    p = parent.fit.execution_plan(plan, rules, 8)
    results = {}
    for key, spec in settings["new_targets"].items():
        target = parent.FamilyTarget(spec, family["family"])
        truth = target.exact()
        reference = parent.storage.truth_check(target, truth, settings)
        case = (
            target,
            parent.tail_proposal(),
            truth,
            target.masses.tolist(),
            target.integrand(truth),
        )
        train, _ = parent.fit.trial(case, plan, rules, int(key), 0)
        if train["status"] != "complete":
            raise ValueError(train["error"])
        verified = parent.fit.validate(train, case, plan, rules, int(key), 0)
        ledger = parent.rule.cost(train["work_stages"]["physical_geometry"], p, original)
        info = compare(case, train, p, plan, settings)
        total = info["charges"]["total"] + verified
        if (
            verified != ledger["evaluation"]
            or train["work"]["total"] != ledger["training"] - ledger["selection"] + verified
            or ledger["standalone"] > plan["maximum_prospective_standalone_target_evaluations"]
            or total >= p["maximum_target_evaluations"]
        ):
            raise ValueError("fitted cost check failed")
        results[key] = dict(
            **info,
            maximum_truth_error=reference["maximum_error"],
            verification=verified,
            projected_standalone=ledger["standalone"],
            total=total,
        )
    return dict(
        config_sha256=CONFIG_SHA, checked=results, numerical_certified=False, ranking_ready=False
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
