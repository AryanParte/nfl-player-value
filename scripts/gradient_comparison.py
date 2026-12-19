"""Pair original physical controls with a fixed affine gradient augmentation."""

import numpy as np

from nfl_value.component_allocation import component_integrals, weighted_total
from nfl_value.control_variates import METHOD, training_points, FittedControl
from nfl_value.ingestion import sha256
from nfl_value.mode_proposal import Work
from nfl_value.protective_mixture import fit_protective_mixture
from scripts import within_stratum_study as paired
from scripts.family_controls import fit_coefficients
from scripts.within_stratum_span import project

parent = paired.parent
ARMS = ("physical", "gradient")


def rename(values, reverse=False):
    # Use the existing two-slot variance and gate functions without editing
    # their pinned source. Keep the method names explicit in saved records.
    keys = dict(zip(paired.ARMS, ARMS, strict=True))
    if reverse:
        keys = {v: k for k, v in keys.items()}
    return {keys.get(k, k): v for k, v in values.items()}


class TrainingMatrix:
    def __init__(self, x, q, h):
        self.x, self.q, self.h = x, q, h

    def features(self, x, q):
        if x is not self.x or q is not self.q:
            raise ValueError("features bound to the single fitting batch")
        return self.h


def comparison(target, calc, fine, plan, p, seed, i, j):
    work = Work(p)
    entropy = [seed, 1, i, j]
    row = dict(target=i, trial=j, status="failed", entropy=entropy)
    phase = "geometry"
    training = []

    def density(x):
        return target.logpdf(x) + np.log1p(calc.amplitude * np.sin(x.sum(axis=1)))

    def coarse(x, q):
        work.charge(phase, len(x))
        y, h = calc.evaluate(x, q)
        if phase == "training":
            training.append(h)
        return y

    try:
        sampling = fit_protective_mixture(
            density,
            parent.tail_proposal(),
            entropy=[*entropy, 90],
            plan=p,
            work=parent.fit.ProposalWork(work),
        )
        row.update(
            geometry=sampling.diagnostics, geometry_calls=work.total, standalone=work.total + 139264
        )
        if row["standalone"] > plan["maximum_prospective_standalone_target_evaluations"]:
            raise ValueError("standalone call cap")
        phase = "training"
        pooled, cache = parent.blend.fit_cached(coarse, sampling, [*entropy, 92], p, plan, 8, 3)
        x, w, q, y = parent.blend.cached_batch(cache, pooled, sampling, p)
        (extra,) = training
        h = np.column_stack((pooled.basis.features(x, q), extra))
        design = TrainingMatrix(x, q, h)
        beta, info = fit_coefficients(design, x, w, q, y, p["relative_ridge"])
        fits = (
            FittedControl(design, np.pad(pooled.coefficients, ((0, 60), (0, 0))), {}),
            FittedControl(design, beta, info),
        )
        row.update(
            cache=cache,
            physical=pooled.record(),
            gradient=fits[1].record(),
            features_sha256=sha256(extra.astype("<f8").tobytes()),
            reference=(w @ y).tolist(),
        )
        transform = parent.ratio_transform(row["reference"], 8, 3)
        phase = "pilot"
        m = [v[0] for v in sampling.components(METHOD)]
        pilot = component_integrals(
            coarse, sampling, entropy=[*entropy, 93], replicates=8, counts=[32] * 8, fitted=pooled
        )
        row.update(parent.fit.allocation_record(pilot, m, p))
        counts = row["allocation"]["counts"]
        row["training"] = rename(paired.proxy(y, h, fits, transform, m, counts))

        phase = "holdout"
        held, _ = training_points(sampling, [seed, 2, i, j], 8192)
        logq = sampling.logpdf(held, METHOD)
        work.charge("holdout", len(held))
        response, grad = calc.evaluate(held, logq)
        work.charge("verification", len(held))
        check = fine(held, logq) * (1 + calc.amplitude * np.sin(held.sum(axis=1)))[:, None]
        row["holdout_error"] = float(np.max(np.abs(response - check) / (1 + np.abs(check))))
        if not np.allclose(response, check, rtol=1e-10, atol=1e-10):
            raise ValueError("analytic and independent holdout responses differ")
        old = pooled.basis.features(held, logq)
        full = np.column_stack((old, grad))
        row["holdout"] = rename(paired.proxy(response, full, fits, transform, m, counts))
        residual = (response - old @ pooled.coefficients) @ transform
        row["projections"] = {}
        for arm, matrix in zip(ARMS, (old, full), strict=True):
            energy, remaining, error = project(matrix, residual, m, counts)
            if not np.allclose(energy, row["holdout"]["physical"], rtol=1e-10, atol=1e-11):
                raise ValueError("projection and paired energy differ")
            row["projections"][arm] = dict(remaining=remaining.tolist(), error=error)

        phase = "integration"

        def corrected(x, q):
            work.charge("integration", len(x))
            values, features = calc.evaluate(x, q)
            basis = np.column_stack((pooled.basis.features(x, q), features))
            return np.column_stack([values - basis @ f.coefficients for f in fits])

        def correction(x, q):
            work.charge("fine", len(x))
            return fine(x, q) - coarse(x, q)

        components = component_integrals(
            corrected, sampling, entropy=[seed, 3, i, j, 0], replicates=64, counts=counts
        )["plain_components"]
        second = component_integrals(
            correction, sampling, entropy=[seed, 3, i, j, 1], replicates=64, counts=[4] * 8
        )["plain_components"]
        row["coarse"] = {
            k: v.tolist() for k, v in zip(ARMS, np.split(components, 2, axis=2), strict=True)
        }
        row["correction"] = second.tolist()
        if work.total != row["standalone"] + 16384 or any(
            work.counts.get(k) != n
            for k, n in dict(
                training=2048,
                pilot=2048,
                holdout=8192,
                verification=8192,
                integration=133120,
                fine=2048,
            ).items()
        ):
            raise ValueError("unexpected paired target charges")
        phase = "assessment"
        values = [weighted_total(row["coarse"][k], m) for k in ARMS]
        row["scrambles"] = rename(paired.paired_terms(*(v @ transform for v in values)))
        row["assessment"] = {
            k: parent.family_study.assess(
                parent.combine(v, weighted_total(second, m)), 8, target.masses.tolist()
            )
            for k, v in zip(ARMS, values, strict=True)
        }
        if work.clock() - work.started > plan["maximum_seconds_per_trial"]:
            raise ValueError("trial time cap")
        row["status"] = "complete"
    except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
        row.update(stage=phase, error=str(error))
    return dict(**row, calls=work.total, charges=work.counts)
