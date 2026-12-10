"""Bounded inner-error feasibility, with complete profiles and immutable replay."""

import argparse
import json
from pathlib import Path
import socket
import subprocess
from time import perf_counter

import numpy as np
from scipy.integrate import quad_vec
from scipy.stats import norm, t

from nfl_value.conditional_cli import environment
from nfl_value.control_variates import METHOD
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work, WorkLimit
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.two_level_reference import sampling_hash
from scripts import allocation_study
from scripts.conditional_axis import conditional_parameters, conditional_points, integrate_profiles
from scripts.family_controls import fit_family, restore_family

PLAN_HASH = "30c3530804c451db95454932e7c12ad6f13e1813607e41d0e8e3307fd90683a1"
FILES = ("scripts/conditional_axis.py", "scripts/conditional_axis_study.py")
CONFIG = "config/conditional-axis-v1.json"
DESIGN = "docs/CONDITIONAL_AXIS_DESIGN.md"


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def require_plan(plan):
    previous = json.loads(Path(plan["parent_plan"]).read_bytes())
    if (
        sha256(json_bytes(plan)) != PLAN_HASH
        or sha256(json_bytes(previous)) != plan["parent_sha256"]
        or allocation_study.source_hash() != plan["parent_source_sha256"]
    ):
        raise ValueError("conditional-axis design or historical source differs")
    family, parent = allocation_study.require_plan(previous)
    return previous, family, parent


def producer_revision():
    if subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all", "--", *FILES, CONFIG, DESIGN],
        text=True,
    ).strip():
        raise ValueError("commit producer and frozen policy before execution")
    allocation_study.producer_revision()
    return committed_revision()


def scales(reference, n, blocks, plan):
    """Each coordinate keeps its own prior mass, even under control subtraction."""
    mass = np.asarray(reference, float)[np.arange(blocks) * (1 + 3 * n)]
    if not np.isfinite(mass).all() or np.any(mass <= 0):
        raise ValueError("positive plain conditional mass required in every prior block")
    scale = np.r_[np.repeat(mass, 1 + 3 * n), np.repeat(mass, n)]
    tolerance = np.array(
        (
            [plan["inner_mass_tolerance"]]
            + [plan["inner_mean_tolerance_sd"]] * n
            + [plan["inner_cdf_tolerance"]] * (2 * n)
        )
        * blocks
        + [plan["inner_cdf_tolerance"]] * (blocks * n)
    )
    return np.tile(scale, 2), np.tile(tolerance, 2)


def assessment(record, n, blocks, plan):
    shape = (2 * blocks * (1 + 4 * n),)
    rules = {str(order): {"passed": False} for order in plan["orders"]}
    if record["status"] != "complete":
        return dict(reference_verified=False, rules=rules)
    refs = record["references"]
    if len(refs) != 2 or any(
        type(r["success"]) is not bool
        or type(r["evaluations"]) is not int
        or r["evaluations"] < 1
        or not np.isfinite(r["error"])
        or r["error"] < 0
        for r in refs
    ):
        raise ValueError("valid reference convergence and error evidence required")
    values = [np.asarray(r["value"], float) for r in refs]
    if len(refs) != 2 or any(v.shape != shape or not np.isfinite(v).all() for v in values):
        raise ValueError("complete finite reference family required")
    scale, tolerance = scales(values[0], n, blocks, plan)
    disagreement = np.abs(values[0] - values[1]) / scale
    relative_error = [float(r["error"]) / float(scale.min()) for r in refs]
    verified = (
        all(r["success"] for r in refs)
        and max(*relative_error, float(disagreement.max())) <= plan["reference_relative_check"]
    )
    for order in plan["orders"]:
        value = np.asarray(record["approximations"][str(order)], float)
        if value.shape != shape or not np.isfinite(value).all():
            raise ValueError("inner rule omits or corrupts a functional")
        error = np.abs(value - values[0]) / scale
        # Add the reported reference allowance instead of giving it to the candidate.
        ratio = (error + refs[0]["error"] / scale) / tolerance
        rules[str(order)] = dict(
            passed=bool(verified and np.all(ratio <= 1)),
            normalized_absolute_error=error.tolist(),
            tolerance_ratio=ratio.tolist(),
            failing_coordinates=np.flatnonzero(ratio > 1).tolist(),
            maximum_tolerance_ratio=float(ratio.max()),
        )
    return dict(
        reference_verified=bool(verified),
        reference_relative_errors=relative_error,
        maximum_reference_disagreement=float(disagreement.max()),
        rules=rules,
    )


def profile(function, sampling, component, retained, n, blocks, plan, budget):
    counts, refs, approximations = {}, [], {}
    reference_calls = 0
    stage = "inner"

    def counted(points, logq, group):
        nonlocal reference_calls
        count = len(points)
        if group.startswith("reference"):
            if reference_calls + count > plan["maximum_reference_evaluations_per_profile"]:
                raise WorkLimit("per-profile reference budget exhausted")
            reference_calls += count
        budget.charge(group, count)
        counts[group] = counts.get(group, 0) + count
        values = np.asarray(function(points, logq), float)
        if values.shape != (count, 2 * blocks * (1 + 4 * n)) or not np.isfinite(values).all():
            raise ValueError("finite complete conditional functional family required")
        return values

    record = dict(status="failed", approximations=approximations, references=refs)
    try:
        for order in plan["orders"]:
            approximations[str(order)] = integrate_profiles(
                lambda x, q: counted(x, q, f"inner_{order}"),
                sampling,
                component,
                plan["axis"],
                retained,
                order,
            )[0].tolist()
        part = sampling.components(METHOD)[component]
        keep, location, scale, df = conditional_parameters(part, plan["axis"], retained)
        distribution = norm if df is None else t(df)
        for transform in ("real", "unit"):
            stage = f"reference_{transform}"

            def integrand(value):
                if transform == "real":
                    point = np.empty((1, len(keep) + 1))
                    point[:, keep], point[:, plan["axis"]] = retained, value
                    weight = distribution.pdf((value - location[0]) / scale[0]) / scale[0]
                else:
                    point = conditional_points(part, plan["axis"], retained, [value])[0]
                    weight = 1.0
                return counted(point, sampling.logpdf(point, METHOD), stage)[0] * weight

            bounds = (-np.inf, np.inf) if transform == "real" else (0, 1)
            value, error, info = quad_vec(
                integrand,
                *bounds,
                epsabs=plan["reference_epsabs"],
                epsrel=plan["reference_epsrel"],
                norm="max",
                full_output=True,
                limit=512,
            )
            refs.append(
                dict(
                    transform=transform,
                    value=value.tolist(),
                    error=float(error),
                    success=bool(info.success),
                    evaluations=int(info.neval),
                )
            )
        record["status"] = "complete"
    except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
        record.update(error=str(error), stage=stage)
    record["work"] = dict(counts=counts, total=sum(counts.values()))
    try:
        record["assessment"] = assessment(record, n, blocks, plan)
    except ValueError as error:
        record.update(status="failed", stage="assessment", error=str(error))
        record["assessment"] = assessment(record, n, blocks, plan)
    return record


def prospective_work(setup, parent, components, order):
    # The independent allocation pilot is retained in this arithmetic even though
    # the feasibility experiment does not use it to select an inner rule.
    pilot = parent["allocation_replicates"] * parent["allocation_component_nodes"] * components
    available = parent["nodes_per_replicate"]
    outer = available // (components * order)
    actual = components * order * outer
    total = (
        setup
        + pilot
        + parent["replicates"] * (actual + 2 * parent["correction_nodes_per_replicate"])
    )
    return dict(
        outer_nodes_per_component=outer,
        inner_target_calls_per_replicate=actual,
        standalone_target_calls=total,
        arithmetic_feasible=bool(outer >= 2 and not outer & (outer - 1) and actual == available),
        pilot_target_calls=pilot,
    )


def summarize(cases, rows, plan):
    result = dict(
        requested=len(rows),
        complete=sum(r["status"] == "complete" for r in rows),
        failed=sum(r["status"] == "failed" for r in rows),
        unattempted=sum(r["status"] == "unattempted" for r in rows),
        references_verified=sum(r["assessment"]["reference_verified"] for r in rows),
        rules={},
        numerical_certified=False,
        ranking_ready=False,
    )
    for order in plan["orders"]:
        key = str(order)
        passed = sum(r["assessment"]["rules"][key]["passed"] for r in rows)
        arithmetic = all(
            c.get("work_projection", {}).get(key, {}).get("arithmetic_feasible", False)
            and c["work_projection"][key]["standalone_target_calls"]
            <= plan["maximum_standalone_target_evaluations"]
            for c in cases
        )
        result["rules"][key] = dict(
            profiles_passed=passed,
            fixed_work_feasible=arithmetic,
            profile_feasible=bool(passed == len(rows) and len(rows) > 0 and arithmetic),
        )
    result["next_decision"] = (
        "separate_fresh_coverage_design_required"
        if any(v["profile_feasible"] for v in result["rules"].values())
        else "stop_broad_comparison_inner_accuracy_not_established"
    )
    return result


def build(plan, store, revision=None):
    previous, family, parent = require_plan(plan)
    revision = revision or producer_revision()
    budget = Work(
        dict(
            maximum_target_evaluations=plan["maximum_total_evaluations"],
            maximum_seconds_per_trial=plan["maximum_seconds"],
        )
    )
    rows, objects, cases = [], [], []
    n, blocks = len(family["family"]["contrasts"]), len(family["family"]["masses"])
    p = allocation_study.execution_plan(parent, n, previous)
    for target_id in plan["consumed_targets"]:
        case = dict(target=target_id, status="failed", entropy=[plan["base_seed"], 10, target_id])
        remaining = plan["maximum_seconds"] - (perf_counter() - budget.started)
        setup = Work(
            {
                **p,
                "maximum_target_evaluations": min(
                    p["maximum_target_evaluations"],
                    plan["maximum_total_evaluations"] - budget.total,
                ),
                "maximum_seconds_per_trial": min(p["maximum_seconds_per_trial"], remaining),
            }
        )
        sampling = None
        try:
            target, initial, truths, masses, function = allocation_study.fixture(
                target_id, previous, family, parent
            )

            def coarse(x, q):
                return np.asarray(function(x, q)) * (
                    1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1))[:, None]
                )

            def training(x, q):
                setup.charge("fit_coarse", len(x))
                return coarse(x, q)

            def density(x):
                return target.logpdf(x) + np.log1p(
                    p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1))
                )

            sampling = fit_protective_mixture(
                density, initial, entropy=case["entropy"], plan=p, work=setup
            )
            fitted = fit_family(
                training,
                sampling,
                entropy=[*case["entropy"], 2],
                plan=p,
                settings=previous,
                contrasts=n,
                blocks=blocks,
                arm="full_family",
            )
            case.update(
                status="complete",
                geometry=sampling.diagnostics,
                fit=fitted.record(),
                truths=truths,
                masses=masses,
                sampling_sha256=sampling_hash(sampling),
            )

            def evaluate(x, q):
                plain = coarse(x, q)
                return np.column_stack([plain, plain - fitted.adjustment(x, q)])

        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as error:
            case["error"] = str(error)
        case["setup_work"] = setup.record()
        # All fitting target calls remain charged, including failed setup.
        budget.counts["setup"] = budget.counts.get("setup", 0) + setup.total
        parts = sampling.components(METHOD) if sampling is not None else [None] * 8
        case["components"] = len(parts)
        case["work_projection"] = {
            str(k): prospective_work(setup.total, parent, len(parts), k) for k in plan["orders"]
        }
        for j, part in enumerate(parts):
            for index, standardized in enumerate(plan["outer_standardized_profiles"]):
                exhausted = (
                    budget.total + sum(plan["orders"]) > plan["maximum_total_evaluations"]
                    or perf_counter() - budget.started > plan["maximum_seconds"]
                )
                if case["status"] != "complete" or exhausted:
                    row = dict(
                        status="unattempted",
                        error=(
                            "aggregate feasibility budget exhausted"
                            if exhausted
                            else "proposal/control fit failed"
                        ),
                    )
                    row["assessment"] = assessment(row, n, blocks, plan)
                else:
                    keep = [k for k in range(len(part[1])) if k != plan["axis"]]
                    retained = (
                        np.asarray(part[1])[keep]
                        + np.asarray(standardized)
                        @ np.linalg.cholesky(np.asarray(part[2])[np.ix_(keep, keep)]).T
                    )
                    row = profile(evaluate, sampling, j, retained[None], n, blocks, plan, budget)
                    row["retained"] = retained.tolist()
                row.update(target=target_id, component=j, profile=index)
                rows.append(row)
                objects.append(store.put(json_bytes(row)))
            print(json.dumps(dict(target=target_id, component=j, profiles=len(rows))), flush=True)
        cases.append(case)
    manifest = dict(
        experiment=plan["experiment"],
        plan_sha256=PLAN_HASH,
        source_sha256=source_hash(),
        design_sha256=sha256(Path(DESIGN).read_bytes()),
        producer_revision=revision,
        environment=environment({"plan_version": 2}),
        cases=cases,
        objects=objects,
        work=budget.record(),
        summary=summarize(cases, rows, plan),
    )
    digest = store.put(json_bytes(manifest), manifest=True)
    return digest, manifest


def read_result(store, digest, plan):
    previous, family, parent = require_plan(plan)
    manifest = json.loads(store.read(digest, manifest=True))
    if (
        manifest["plan_sha256"] != PLAN_HASH
        or manifest["source_sha256"] != source_hash()
        or manifest["design_sha256"] != sha256(Path(DESIGN).read_bytes())
        or manifest["environment"] != environment({"plan_version": 2})
    ):
        raise ValueError("saved producer or design differs")
    n, blocks = len(family["family"]["contrasts"]), len(family["family"]["masses"])
    rows = [json.loads(store.read(d)) for d in manifest["objects"]]
    expected, work = [], {}
    cases = manifest["cases"]
    if [c["target"] for c in cases] != plan["consumed_targets"]:
        raise ValueError("requested case universe differs")
    p = allocation_study.execution_plan(parent, n, previous)
    for case in cases:
        if case["entropy"] != [plan["base_seed"], 10, case["target"]]:
            raise ValueError("fitting randomization differs")
        if case["status"] == "complete":
            _, initial, truths, masses, _ = allocation_study.fixture(
                case["target"], previous, family, parent
            )
            sampling = restore_protective_mixture(case["geometry"], initial, p)
            if case["components"] != len(sampling.components(METHOD)):
                raise ValueError("case component universe differs")
            restore_family(
                case["fit"],
                sampling,
                entropy=[*case["entropy"], 2],
                plan=p,
                settings=previous,
                contrasts=n,
                blocks=blocks,
                width=blocks * (1 + 4 * n),
            )
            if (
                case["sampling_sha256"] != sampling_hash(sampling)
                or case["truths"] != truths
                or case["masses"] != masses
            ):
                raise ValueError("case identity or known answers differ")
            selected = [r for r in rows if r["target"] == case["target"] and "retained" in r]
            for row in selected:
                part = sampling.components(METHOD)[row["component"]]
                keep = [k for k in range(len(part[1])) if k != plan["axis"]]
                retained = (
                    np.asarray(part[1])[keep]
                    + np.asarray(plan["outer_standardized_profiles"][row["profile"]])
                    @ np.linalg.cholesky(np.asarray(part[2])[np.ix_(keep, keep)]).T
                )
                if retained.tolist() != row["retained"]:
                    raise ValueError("frozen profile coordinates differ")
        elif case["status"] != "failed" or not case.get("error") or case["components"] != 8:
            raise ValueError("failed setup lacks the complete requested universe")
        setup = case["setup_work"]
        if setup["total"] != sum(setup["counts"].values()) or any(
            type(v) is not int or v < 1 for v in setup["counts"].values()
        ):
            raise ValueError("setup work does not conserve")
        work["setup"] = work.get("setup", 0) + setup["total"]
        projection = {
            str(k): prospective_work(setup["total"], parent, case["components"], k)
            for k in plan["orders"]
        }
        if projection != case["work_projection"]:
            raise ValueError("fixed-work projection differs")
        expected.extend(
            (case["target"], j, i)
            for j in range(case["components"])
            for i in range(len(plan["outer_standardized_profiles"]))
        )
    if [(r["target"], r["component"], r["profile"]) for r in rows] != expected:
        raise ValueError("complete ordered profile universe required")
    for row in rows:
        if row["status"] not in ("complete", "failed", "unattempted"):
            raise ValueError("unknown profile status")
        if json_bytes(row["assessment"]) != json_bytes(assessment(row, n, blocks, plan)):
            raise ValueError("inner-error assessment does not reconstruct")
        if row["status"] != "complete" and not row.get("error"):
            raise ValueError("missing failure reason")
        w = row.get("work", dict(counts={}, total=0))
        if set(w["counts"]) - {
            "reference_real",
            "reference_unit",
            *[f"inner_{k}" for k in plan["orders"]],
        }:
            raise ValueError("unknown work group")
        if w["total"] != sum(w["counts"].values()) or any(
            type(v) is not int or v < 1 for v in w["counts"].values()
        ):
            raise ValueError("profile work does not conserve")
        for key, value in w["counts"].items():
            work[key] = work.get(key, 0) + value
        if (
            sum(v for k, v in w["counts"].items() if k.startswith("reference"))
            > plan["maximum_reference_evaluations_per_profile"]
        ):
            raise ValueError("reference verification budget exceeded")
        if row["status"] == "complete":
            if [r["transform"] for r in row["references"]] != ["real", "unit"]:
                raise ValueError("independent reference coordinates differ")
            expected_work = {
                **{f"inner_{k}": k for k in plan["orders"]},
                **{f"reference_{r['transform']}": r["evaluations"] for r in row["references"]},
            }
            if w["counts"] != expected_work:
                raise ValueError("executed rule/reference work differs")
    if (
        manifest["work"] != dict(counts=work, total=sum(work.values()))
        or sum(work.values()) > plan["maximum_total_evaluations"]
    ):
        raise ValueError("complete study budget differs")
    if json_bytes(manifest["summary"]) != json_bytes(summarize(cases, rows, plan)):
        raise ValueError("feasibility decision does not reconstruct")
    store.verify_inventory({("objects", d) for d in manifest["objects"]} | {("manifests", digest)})
    return manifest, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("command", choices=("build", "verify", "replay"))
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    plan = json.loads(Path(CONFIG).read_bytes())
    store = EvidenceStore(args.store, compare=args.command == "replay")
    if args.command == "build":
        digest, manifest = build(plan, store)
    else:
        if not args.digest:
            parser.error("saved manifest digest required")
        digest = args.digest
        manifest, _ = read_result(store, digest, plan)
        if args.command == "replay":
            producer_revision()
            actual, _ = build(plan, store, revision=manifest["producer_revision"])
            if actual != digest:
                raise ValueError("exact replay differs")
    print(
        json.dumps(dict(manifest=digest, summary=manifest["summary"], work=manifest["work"])),
        flush=True,
    )


if __name__ == "__main__":
    main()
