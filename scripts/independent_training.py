"""Average full control functions while measuring training variation separately."""

import numpy as np

from nfl_value.component_allocation import component_integrals, weighted_total
from nfl_value.control_variates import METHOD, training_points
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.protective_mixture import fit_protective_mixture
from scripts.analyze_gradient_study import gaussian_margin
from scripts.family_controls import fit_coefficients
from scripts.gradient_comparison import parent, TrainingMatrix
from scripts.training_risk import decompose, reconcile


def train(calc, sampling, entropy, plan, p, work, *, anchor=False):
    features = []

    def evaluate(x, q):
        work.charge("anchor" if anchor else "training", len(x))
        y, grad = calc.evaluate(x, q)
        features.append(grad)
        return y

    physical, cache = parent.blend.fit_cached(evaluate, sampling, entropy, p, plan, 8, 3)
    x, w, q, y = parent.blend.cached_batch(cache, physical, sampling, p)
    identity = dict(
        entropy=entropy,
        points=cache["points_sha256"],
        physical=sha256(json_bytes(physical.record())),
    )
    if anchor:
        return identity, physical, w @ y
    (grad,) = features
    h = np.column_stack((physical.basis.features(x, q), grad))
    beta, info = fit_coefficients(TrainingMatrix(x, q, h), x, w, q, y, p["relative_ridge"])
    identity["gradient"] = sha256(json_bytes([beta.tolist(), info]))
    return identity, physical, beta


def verify_domains(fits, entropy):
    expected = [entropy(j) for j in (2, 4, 5, 6, 7)]
    if [fit["entropy"] for fit in fits] != expected or len({f["points"] for f in fits}) != 5:
        raise ValueError("distinct training domains and one separate anchor required")


def residuals(x, q, response, gradient, anchor, pairs):
    # The selected endpoint directions change across training draws.
    # Evaluate each trained function in its own basis before any averaging.
    old, new = [], []
    for fitted, beta in pairs:
        h = fitted.basis.features(x, q)
        old.append(response - h @ fitted.coefficients)
        new.append(response - np.column_stack((h, gradient)) @ beta)
    return np.column_stack([response - anchor.adjustment(x, q), *old, *new])


def quantities(values):
    # Anchor followed by four physical and four matched gradient residuals.
    z = np.asarray(values, float)
    if z.shape[-1] != 9 * 99 or not np.isfinite(z).all():
        raise ValueError("one anchor and eight complete finite response families required")
    y = np.stack(np.split(z, 9, axis=-1))
    return y[0], y[1:5], y[5:]


def diagnostics(values, transform, masses, counts):
    # Evaluation rows are nested within components. For randomized totals,
    # use a single group with one row per scramble after mass weighting.
    anchor, paired, gradients = quantities(values)
    risk = decompose(paired @ transform, gradients @ transform, masses, counts)
    weights = np.asarray(masses) ** 2 / counts

    def variance(x):
        return weights @ np.var(x @ transform, axis=1)

    baseline = variance(anchor)
    candidate = variance(gradients.mean(axis=0))
    reconcile(candidate, risk["gradient"]["averaged"])
    reconcile(variance(paired.mean(axis=0)), risk["physical"]["averaged"])
    return dict(physical=baseline.tolist(), gradient=candidate.tolist()), risk


def randomized(coarse, masses, transform):
    draws = np.asarray(coarse, float)
    if draws.shape != (64, 8, 9 * 99):
        raise ValueError("all component estimates required")
    totals = weighted_total(draws, masses)
    empirical, risk = diagnostics(totals[None, :, :], transform, [1.0], [1])
    anchor, _, gradients = quantities(draws)
    methods = dict(physical=anchor, gradient=gradients.mean(axis=0))
    return empirical, risk, methods


def comparison(target, calc, fine, plan, p, seed, i, j):
    work = Work(p)
    row = dict(target=i, trial=j, status="failed", fits=[])
    stage = "geometry"

    def entropy(purpose):
        return [seed, purpose, i, j]

    def density(x):
        return target.logpdf(x) + np.log1p(calc.amplitude * np.sin(x.sum(axis=1)))

    def raw(x, q):
        work.charge(stage, len(x))
        return calc.evaluate(x, q)[0]

    try:
        sampling = fit_protective_mixture(
            density,
            parent.tail_proposal(),
            entropy=entropy(1),
            plan=p,
            work=parent.fit.ProposalWork(work),
        )
        row.update(
            geometry=sampling.diagnostics, geometry_calls=work.total, standalone=work.total + 147456
        )
        if row["standalone"] > plan["maximum_prospective_standalone_target_evaluations"]:
            raise ValueError("standalone call cap")
        row["margin"] = gaussian_margin(sampling, np.linalg.eigvalsh(target.covariances).max())
        stage = "anchor"
        identity, anchor, reference = train(calc, sampling, entropy(2), plan, p, work, anchor=True)
        row["fits"].append(identity)
        row["reference"] = reference.tolist()
        transform = parent.ratio_transform(reference, 8, 3)
        stage = "pilot"
        masses = [v[0] for v in sampling.components(METHOD)]
        pilot = component_integrals(
            raw, sampling, entropy=entropy(3), replicates=8, counts=[32] * 8, fitted=anchor
        )
        row.update(parent.fit.allocation_record(pilot, masses, p))
        counts = row["allocation"]["counts"]
        stage = "training"
        pairs = []
        for k in range(4, 8):
            identity, fitted, beta = train(calc, sampling, entropy(k), plan, p, work)
            row["fits"].append(identity)
            pairs.append((fitted, beta))
        verify_domains(row["fits"], entropy)

        stage = "holdout"
        held, _ = training_points(sampling, entropy(8), 8192)
        logq = sampling.logpdf(held, METHOD)
        work.charge(stage, len(held))
        response, grad = calc.evaluate(held, logq)
        work.charge("verification", len(held))
        check = fine(held, logq) * (1 + calc.amplitude * np.sin(held.sum(axis=1)))[:, None]
        row["holdout_error"] = float(np.max(np.abs(response - check) / (1 + np.abs(check))))
        if not np.allclose(response, check, rtol=1e-10, atol=1e-10):
            raise ValueError("independent holdout response differs")
        held_values = residuals(held, logq, response, grad, anchor, pairs).reshape(8, 1024, -1)
        row["holdout"], row["point_risk"] = diagnostics(held_values, transform, masses, counts)
        del held_values

        stage = "integration"

        def joint(x, q):
            work.charge(stage, len(x))
            return residuals(x, q, *calc.evaluate(x, q), anchor, pairs)

        def correction(x, q):
            work.charge("fine", len(x))
            return fine(x, q) - raw(x, q)

        coarse = component_integrals(
            joint, sampling, entropy=entropy(9), replicates=64, counts=counts
        )["plain_components"]
        second = component_integrals(
            correction, sampling, entropy=entropy(10), replicates=64, counts=[4] * 8
        )["plain_components"]
        row.update(coarse=coarse.tolist(), correction=second.tolist())
        stage = "assessment"
        row["scrambles"], row["net_risk"], methods = randomized(coarse, masses, transform)
        row["assessment"] = {
            name: parent.family_study.assess(
                parent.combine(weighted_total(values, masses), weighted_total(second, masses)),
                8,
                target.masses.tolist(),
            )
            for name, values in methods.items()
        }
        if work.clock() - work.started > plan["maximum_seconds_per_trial"]:
            raise ValueError("trial time cap")
        if work.total != row["standalone"] + 16384 or any(
            work.counts.get(k) != n
            for k, n in dict(
                anchor=2048,
                training=8192,
                pilot=2048,
                holdout=8192,
                verification=8192,
                integration=133120,
                fine=2048,
            ).items()
        ):
            raise ValueError("unexpected charges")
        row["status"] = "complete"
    except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
        row.update(stage=stage, error=str(exc))
    return dict(**row, calls=work.total, charges=work.counts)
