"""Candidate-only four-fit integration, with the December 18 estimator unchanged."""

import numpy as np

from nfl_value.component_allocation import component_integrals, pilot_allocation, weighted_total
from nfl_value.control_variates import METHOD
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.protective_mixture import fit_protective_mixture
from scripts import independent_study as screen, independent_training as fit
from scripts.independent_coverage import invert

CHARGES = dict(anchor=2048, pilot=2048, training=8192, integration=133120, fine=2048)
COORDINATES = 99
SHAPE = (64, 8, COORDINATES)
parent = screen.parent


def fixture(spec, p, family):
    target = parent.FamilyTarget(spec, family)
    truth = target.exact()
    check = screen.storage.truth_check(target, truth, {"truth_check_tolerance": 1e-8})
    calc = screen.previous.GradientFamily(target, truth, p["known_surrogate_amplitude"])
    return (target, calc, target.integrand(truth)), check


def residuals(x, q, response, gradient, pairs):
    if len(pairs) != 4:
        raise ValueError("exactly four separately trained functions required")
    columns = []
    for physical, beta in pairs:
        h = physical.basis.features(x, q)
        columns.append(response - np.column_stack((h, gradient)) @ beta)
    return np.column_stack(columns)


def reduce_components(parts):
    # Hold the reduction order fixed. Each input is already a stratum mean.
    if parts.shape != (4, *SHAPE) or not np.isfinite(parts).all():
        raise ValueError("finite per-fit component means required")
    return parts.mean(axis=0), sha256(parts.astype("<f8", copy=False).tobytes())


def totals(row):
    m = row["mixture_masses"]
    coarse, correction = (np.asarray(row[key], float) for key in ("coarse", "correction"))
    if coarse.shape != SHAPE or correction.shape != SHAPE:
        raise ValueError("incomplete replicate, component or response family")
    return weighted_total(coarse, m), weighted_total(correction, m)


def candidate(args, plan, p, seed, i, j):
    target, calc, fine = args
    # Enforce the standalone budget during execution too.
    work = Work(
        {
            **p,
            "maximum_target_evaluations": plan["maximum_prospective_standalone_target_evaluations"],
        }
    )
    row = dict(target=i, trial=j, seed=seed, status="failed", fits=[])
    stage = "geometry"

    def entropy(k):
        return [seed, k, i, j]

    def density(x):
        return target.logpdf(x) + np.log1p(calc.amplitude * np.sin(x.sum(axis=1)))

    def evaluate(x, q):
        work.charge(stage, len(x))
        return calc.evaluate(x, q)

    def correction(x, q):
        work.charge("fine", len(x))
        return fine(x, q) - evaluate(x, q)[0]

    try:
        sampling = fit_protective_mixture(
            density,
            parent.tail_proposal(),
            entropy=entropy(1),
            plan=p,
            work=parent.fit.ProposalWork(work),
        )
        row.update(geometry=sampling.diagnostics, geometry_calls=work.total)
        if work.total + sum(CHARGES.values()) > work.plan["maximum_target_evaluations"]:
            raise ValueError("standalone call cap")
        row["margin"] = fit.gaussian_margin(sampling, np.linalg.eigvalsh(target.covariances).max())
        stage = "anchor"
        identity, anchor, ref = fit.train(calc, sampling, entropy(2), plan, p, work, anchor=True)
        row["fits"].append(identity)
        row["reference"] = ref.tolist()
        parent.ratio_transform(ref, 8, 3)
        m = [c[0] for c in sampling.components(METHOD)]
        stage = "pilot"
        pilot = component_integrals(
            lambda x, q: evaluate(x, q)[0],
            sampling,
            entropy=entropy(3),
            replicates=8,
            counts=[32] * 8,
            fitted=anchor,
        )
        row.update(parent.fit.allocation_record(pilot, m, p))
        stage = "training"
        pairs = []
        for k in range(4, 8):
            identity, fitted, beta = fit.train(calc, sampling, entropy(k), plan, p, work)
            row["fits"].append(identity)
            pairs.append((fitted, beta))
        fit.verify_domains(row["fits"], entropy)

        stage = "integration"
        raw = component_integrals(
            lambda x, q: residuals(x, q, *evaluate(x, q), pairs),
            sampling,
            entropy=entropy(9),
            replicates=64,
            counts=row["allocation"]["counts"],
        )
        components = np.stack(np.split(raw["plain_components"], 4, axis=-1))
        means, row["member_sha256"] = reduce_components(components)
        second = component_integrals(
            correction, sampling, entropy=entropy(10), replicates=64, counts=[4] * 8
        )["plain_components"]
        row.update(coarse=means.tolist(), correction=second.tolist())
        stage = "assessment"
        row["assessment"] = parent.family_study.assess(
            parent.combine(*totals(row)), 8, target.masses.tolist()
        )
        if work.clock() - work.started > p["maximum_seconds_per_trial"]:
            raise ValueError("trial time cap")
        check_work(work.counts, work.total, row["geometry_calls"])
        row["status"] = "complete"
    except (ArithmeticError, ValueError, np.linalg.LinAlgError) as exc:
        row.update(stage=stage, error=str(exc))
    return dict(**row, calls=work.total, charges=work.counts)


def check_work(charges, total, geometry):
    if (
        any(charges.get(k) != v for k, v in CHARGES.items())
        or any(type(v) is not int or v <= 0 for v in charges.values())
        or total != sum(charges.values())
        or total != geometry + sum(CHARGES.values())
        or total > 160000
        or geometry <= 0
    ):
        raise ValueError("unexpected candidate work")


def verify(row, p, family, spec, seed, i, j):
    """Reconstruct decisions from saved raw components, separate from byte replay."""
    if (row["seed"], row["target"], row["trial"]) != (seed, i, j):
        raise ValueError("candidate identity differs")
    if row["status"] != "complete":
        raise ValueError("candidate did not complete")
    fit.verify_domains(row["fits"], lambda k: [seed, k, i, j])
    check_work(row["charges"], row["calls"], row["geometry_calls"])
    sample = parent.restore_protective_mixture(row["geometry"], parent.tail_proposal(), p)
    m = [part[0] for part in sample.components(METHOD)]
    margin = fit.gaussian_margin(sample, np.linalg.eigvalsh(spec["covariances"]).max())
    allocation = pilot_allocation(row["pilot_plain"], row["pilot_controlled"], m, p)
    if (
        m != row["mixture_masses"]
        or margin != row["margin"]
        or json_bytes(allocation) != json_bytes(row["allocation"])
    ):
        raise ValueError("pilot, protection or masses differ")
    parent.ratio_transform(row["reference"], 8, 3)
    a, b = totals(row)
    result = parent.family_study.assess(parent.combine(a, b), 8, family["masses"])
    if json_bytes(result) != json_bytes(row["assessment"]):
        raise ValueError("confidence construction differs")
    return invert(a, b, family["masses"], result)


def equivalent(original, lean):
    """Compare the candidate path extracted from a full diagnostic trial."""
    if original["status"] != "complete" or lean["status"] != "complete":
        raise ValueError("both calculations must complete")
    if any(
        json_bytes(lean[k]) != json_bytes(original[k])
        for k in (
            "target",
            "trial",
            "geometry",
            "geometry_calls",
            "fits",
            "reference",
            "margin",
            "pilot_plain",
            "pilot_controlled",
            "mixture_masses",
            "allocation",
            "correction",
        )
    ):
        raise ValueError("shared sampling, training or correction differs")
    if (
        original["charges"] != {**lean["charges"], "holdout": 8192, "verification": 8192}
        or original["standalone"] != lean["calls"]
        or original["calls"] != lean["calls"] + 16384
        or original["calls"] > 200000
    ):
        raise ValueError("unexpected diagnostic or candidate cost")
    _, _, members = fit.quantities(original["coarse"])
    means, digest = reduce_components(members)
    if digest != lean["member_sha256"] or json_bytes(means.tolist()) != json_bytes(lean["coarse"]):
        raise ValueError("individual fits or averaged component means differ")
    if json_bytes(original["assessment"]["gradient"]) != json_bytes(lean["assessment"]):
        raise ValueError("intervals or decisions differ")
