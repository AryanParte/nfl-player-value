"""Frozen development-split feasibility, retained failures and exact offline replay."""

import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from time import perf_counter
import zlib

import numpy as np

from nfl_value.component_allocation import component_integrals, pilot_allocation, power_two
from nfl_value.conditional_cli import environment
from nfl_value.control_variates import METHOD, training_points
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.two_level_reference import sampling_hash
from scripts import amortized_controls as controls, family_study, inner_residual_study as previous
from scripts.family_controls import fit_family, restore_family

CONFIG = "config/amortized-control-v1.json"
PLAN_HASH = "6fb4be0ac4bd7fbb1fac397b96dc9b2e0720ee9aeb95e3b6161eb332e254d54e"
FILES = ("scripts/amortized_controls.py", "scripts/amortized_study.py")


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def require_plan(plan):
    parent = json.loads(Path(plan["parent_plan"]).read_bytes())
    if (
        sha256(json_bytes(plan)) != PLAN_HASH
        or sha256(json_bytes(parent)) != plan["parent_sha256"]
        or previous.source_hash() != plan["parent_source_sha256"]
    ):
        raise ValueError("frozen amortized design or dependency differs")
    return parent, previous.require_plan(parent)


def producer_revision():
    dirty = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--untracked-files=all",
            "--",
            *FILES,
            CONFIG,
            "docs/AMORTIZED_CONTROL_DESIGN.md",
        ],
        text=True,
    )
    if dirty.strip():
        raise ValueError("commit design and producer before development outcomes")
    previous.producer_revision()
    return committed_revision()


def identity(plan, target, trial):
    return dict(target=target, trial=trial, fitting_entropy=[plan["base_seed"], 1, target, trial])


def execution_plan(plan, parent, n):
    return {
        **family_study.execution_plan(parent, n),
        "maximum_target_evaluations": plan["maximum_diagnostic_target_evaluations"],
        "maximum_seconds_per_trial": plan["maximum_seconds_per_trial"],
    }


def trial(fixture, plan, parent, target_id, trial_id):
    target, initial, truths, _, function = fixture
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(plan, parent, n)
    row = dict(status="failed", **identity(plan, target_id, trial_id), component_fits=[])
    fitting = row["fitting_entropy"]
    work, started, stage = Work(p), perf_counter(), "proposal"

    def coarse(x, q):
        work.charge("coarse_evaluation", len(x))
        return np.asarray(function(x, q)) * (
            1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1))[:, None]
        )

    def density(x):
        return target.logpdf(x) + np.log1p(p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))

    try:
        sampling = fit_protective_mixture(density, initial, entropy=fitting, plan=p, work=work)
        row["geometry"], stage = sampling.diagnostics, "baseline_fit"
        baseline = fit_family(
            coarse,
            sampling,
            entropy=[*fitting, 2],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            arm="full_family",
        )
        row["baseline_fit"], stage = baseline.record(), "baseline_allocation"
        parts = sampling.components(METHOD)
        masses = [part[0] for part in parts]
        pilot = component_integrals(
            coarse,
            sampling,
            entropy=[*fitting, 30],
            replicates=p["allocation_replicates"],
            counts=[p["allocation_component_nodes"]] * len(parts),
            fitted=baseline,
        )
        allocation = pilot_allocation(
            pilot["plain_components"], pilot["controlled_components"], masses, p
        )
        row.update(
            sampling_sha256=sampling_hash(sampling),
            mixture_masses=masses,
            pilot_plain=pilot["plain_components"].tolist(),
            pilot_controlled=pilot["controlled_components"].tolist(),
            allocation=allocation,
        )
        stage = "amortized_fit"
        nodes = plan["training_nodes_per_component"]
        x, weights = training_points(sampling, [*fitting, 50], nodes * len(parts))
        q = sampling.logpdf(x, METHOD)
        raw = coarse(x, q)
        row["training_reference"] = (weights @ raw).tolist()
        transform = controls.ratio_transform(row["training_reference"], n, blocks)
        y = raw - baseline.adjustment(x, q)
        row["training_floor"], row["training_terms"] = [], []
        for j, part in enumerate(parts):
            sl = slice(j * nodes, (j + 1) * nodes)
            basis, coefficient, record = controls.fit(
                part,
                x[sl],
                q[sl],
                y[sl],
                order=plan["order"],
                knots=plan["knots"],
                ridge=plan["relative_ridge"],
                entropy=[*fitting, 50, j],
            )
            row["component_fits"].append(record)
            adjusted = basis.features(x[sl], q[sl]) @ coefficient
            row["training_terms"].append(
                controls.variance_terms(y[sl] @ transform, adjusted @ transform)
            )
            row["training_floor"].append(
                controls.training_floor(basis, x[sl], q[sl], y[sl] @ transform)
            )
        row["prospective_standalone_target_calls"] = work.total + p["replicates"] * (
            p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"]
        )
        stage = "independent_diagnostic"
        nodes = plan["diagnostic_nodes_per_component"]
        dx, _ = training_points(sampling, [*fitting, 51], nodes * len(parts))
        dq = sampling.logpdf(dx, METHOD)
        dy = coarse(dx, dq) - baseline.adjustment(dx, dq)
        row["diagnostic_terms"], row["diagnostic_hashes"] = [], []
        for j, part in enumerate(parts):
            sl = slice(j * nodes, (j + 1) * nodes)
            basis, coefficient = controls.restore(
                row["component_fits"][j],
                part,
                order=plan["order"],
                knots=plan["knots"],
                entropy=[*fitting, 50, j],
                nodes=plan["training_nodes_per_component"],
                ridge=plan["relative_ridge"],
                width=y.shape[1],
            )
            adjusted = basis.features(dx[sl], dq[sl]) @ coefficient
            row["diagnostic_terms"].append(
                controls.variance_terms(dy[sl] @ transform, adjusted @ transform)
            )
            row["diagnostic_hashes"].append(
                dict(
                    entropy=[*fitting, 51, j],
                    points_sha256=controls.array_hash(dx[sl]),
                    responses_sha256=controls.array_hash(dy[sl]),
                )
            )
        if perf_counter() - started > plan["maximum_seconds_per_trial"]:
            raise ValueError("per-trial time limit")
        row["status"] = "complete"
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
        row.update(error=str(error), failed_stage=stage)
    row["work"] = work.record()
    return row, perf_counter() - started


def aggregate(row, name):
    terms, masses, counts = row[name], row["mixture_masses"], row["allocation"]["counts"]
    if (
        not len(masses)
        or len(terms) != len(masses)
        or len(counts) != len(masses)
        or not np.isfinite(masses).all()
        or np.any(np.asarray(masses) <= 0)
        or not np.isclose(sum(masses), 1, rtol=0, atol=1e-12)
        or not all(power_two(n) for n in counts)
    ):
        raise ValueError("complete component diagnostics required")
    result = {}
    for key in ("baseline", "adjustment", "minus_twice_covariance", "residual"):
        values = np.asarray([t[key] for t in terms], float)
        if values.ndim != 2 or not np.isfinite(values).all():
            raise ValueError("finite complete diagnostic coordinates required")
        if key != "minus_twice_covariance" and np.any(values < 0):
            raise ValueError("negative empirical variance")
        result[key] = np.sum(values * (np.square(masses) / counts)[:, None], axis=0)
    if not np.allclose(
        result["baseline"] + result["adjustment"] + result["minus_twice_covariance"],
        result["residual"],
        rtol=1e-10,
        atol=1e-10,
    ):
        raise ValueError("component diagnostic accounting differs")
    return result


def summarize(records, plan):
    results = {}
    for i in plan["targets"]:
        rows = records[str(i)]
        if sorted(r["trial"] for r in rows) != list(range(plan["trials"])):
            raise ValueError("complete unique requested trial universe required")
        complete = [r for r in rows if r["status"] == "complete"]
        result = dict(
            requested=len(rows),
            complete=len(complete),
            failed=sum(r["status"] == "failed" for r in rows),
            unattempted=sum(r["status"] == "unattempted" for r in rows),
            feasibility_passed=False,
        )
        if len(complete) == plan["trials"]:
            components = [aggregate(r, "diagnostic_terms") for r in complete]
            totals = {k: sum(c[k] for c in components) for k in components[0]}
            base, residual = totals["baseline"], totals["residual"]
            ratios = np.divide(residual, base, out=np.ones_like(base), where=base > 0)
            zero_failure = bool(np.any((base == 0) & (residual != 0)))
            total_ratio = float(residual.sum() / base.sum()) if base.sum() > 0 else None
            limit = plan[
                "maximum_curved_energy_ratio" if i in (20, 26) else "maximum_mixture_energy_ratio"
            ]
            budget = max(r["prospective_standalone_target_calls"] for r in complete)
            result.update(
                diagnostic_totals={k: v.tolist() for k, v in totals.items()},
                coordinate_variance_ratios=[
                    None if b == 0 and v != 0 else float(r)
                    for b, v, r in zip(base, residual, ratios)
                ],
                total_energy_ratio=total_ratio,
                maximum_coordinate_variance_ratio=None if zero_failure else float(ratios.max()),
                zero_baseline_failure=zero_failure,
                maximum_prospective_work=budget,
                feasibility_passed=bool(
                    total_ratio is not None
                    and total_ratio <= limit
                    and not zero_failure
                    and ratios.max() <= plan["maximum_coordinate_variance_ratio"]
                    and budget <= plan["maximum_prospective_standalone_target_evaluations"]
                ),
            )
        results[str(i)] = result
    return results


def validate(row, fixture, plan, parent, i, j):
    if any(row.get(k) != v for k, v in identity(plan, i, j).items()):
        raise ValueError("development trial or entropy identity differs")
    if row.get("status") not in ("complete", "failed", "unattempted"):
        raise ValueError("unknown construction status")
    if row["status"] == "unattempted":
        if set(row) != set(identity(plan, i, j)) | {"status", "error"} or row["error"] not in (
            "aggregate time limit",
            "storage limit",
        ):
            raise ValueError("unattempted identity hides work")
        return
    work = row["work"]
    if (
        any(type(c) is not int or c < 1 for c in work["counts"].values())
        or work["total"] != sum(work["counts"].values())
        or work["total"] > plan["maximum_diagnostic_target_evaluations"]
    ):
        raise ValueError("target work accounting differs")
    if row["status"] == "failed":
        if not row.get("error") or not row.get("failed_stage"):
            raise ValueError("missing failure diagnosis")
        return
    _, initial, truths, _, _ = fixture
    n, blocks = len(truths[0]["mean"]), len(truths)
    p, width = execution_plan(plan, parent, n), blocks * (1 + 4 * n)
    sampling = restore_protective_mixture(row["geometry"], initial, p)
    parts, fitting = sampling.components(METHOD), row["fitting_entropy"]
    if row["sampling_sha256"] != sampling_hash(sampling) or row["mixture_masses"] != [
        p[0] for p in parts
    ]:
        raise ValueError("proposal or original component masses differ")
    restore_family(
        row["baseline_fit"],
        sampling,
        entropy=[*fitting, 2],
        plan=p,
        settings=plan,
        contrasts=n,
        blocks=blocks,
        width=width,
    )
    allocation = pilot_allocation(
        np.asarray(row["pilot_plain"]),
        np.asarray(row["pilot_controlled"]),
        row["mixture_masses"],
        p,
    )
    if allocation != row["allocation"]:
        raise ValueError("baseline allocation changed")
    controls.ratio_transform(row["training_reference"], n, blocks)
    if any(
        len(row[k]) != len(parts) for k in ("component_fits", "diagnostic_hashes", "training_floor")
    ):
        raise ValueError("complete component fits and diagnostics required")
    train_x, _ = training_points(
        sampling, [*fitting, 50], plan["training_nodes_per_component"] * len(parts)
    )
    diag_x, _ = training_points(
        sampling, [*fitting, 51], plan["diagnostic_nodes_per_component"] * len(parts)
    )
    for j, part in enumerate(parts):
        fit, diagnostic = row["component_fits"][j], row["diagnostic_hashes"][j]
        controls.restore(
            fit,
            part,
            order=plan["order"],
            knots=plan["knots"],
            entropy=[*fitting, 50, j],
            nodes=plan["training_nodes_per_component"],
            ridge=plan["relative_ridge"],
            width=width,
        )
        nt, nd = plan["training_nodes_per_component"], plan["diagnostic_nodes_per_component"]
        if (
            fit["points_sha256"] != controls.array_hash(train_x[j * nt : (j + 1) * nt])
            or diagnostic["entropy"] != [*fitting, 51, j]
            or diagnostic["points_sha256"] != controls.array_hash(diag_x[j * nd : (j + 1) * nd])
            or diagnostic["points_sha256"] == fit["points_sha256"]
        ):
            raise ValueError("fitting/diagnostic separation differs")
    for key in ("training_terms", "diagnostic_terms"):
        if aggregate(row, key)["residual"].shape != (width,):
            raise ValueError("missing prior or functional diagnostic")
    expected = (
        work["total"]
        - plan["diagnostic_nodes_per_component"] * len(parts)
        + p["replicates"] * (p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"])
    )
    if row["prospective_standalone_target_calls"] != expected:
        raise ValueError("prospective standalone work differs")


def fixtures(plan):
    old, (allocation, family, parent) = require_plan(plan)
    return parent, {
        i: previous.fixture(i, old, allocation, family, parent) for i in plan["targets"]
    }


def build(output, plan, revision, *, stops=None, progress=print):
    parent, cases = fixtures(plan)
    if stops and not output.compare:
        raise ValueError("saved stops only permitted during read-only replay")
    started, stored, objects, timings = perf_counter(), 0, {}, {}
    records = {str(i): [] for i in plan["targets"]}
    for i in plan["targets"]:
        for j in range(plan["trials"]):
            key = f"{i}/{j}"
            reason = (stops or {}).get(key)
            if not reason and perf_counter() - started >= plan["maximum_seconds_total"]:
                reason = "aggregate time limit"
            if (
                not reason
                and not output.compare
                and (
                    stored + previous.MAX_RECORD_BYTES + previous.MANIFEST_RESERVE
                    > plan["maximum_stored_bytes"]
                    or shutil.disk_usage(output.root).free - previous.MAX_RECORD_BYTES
                    < plan["minimum_free_bytes"]
                )
            ):
                reason = "storage limit"
            if reason:
                row = dict(**identity(plan, i, j), status="unattempted", error=reason)
            else:
                row, timings[key] = trial(cases[i], plan, parent, i, j)
            validate(row, cases[i], plan, parent, i, j)
            body, logical, size = previous.encode(row)
            objects[key] = dict(sha256=output.put(body), logical_sha256=logical, logical_bytes=size)
            stored += len(body)
            records[str(i)].append(row)
            progress(f"{key}: {row['status']}")
    summaries = summarize(records, plan)
    manifest = dict(
        experiment=plan["experiment"],
        plan=plan,
        plan_sha256=PLAN_HASH,
        source_sha256=source_hash(),
        code_revision=revision,
        environment=environment({"plan_version": 2}),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        objects=objects,
        summaries=summaries,
        decision="eligible_for_separate_coverage_design"
        if all(s["feasibility_passed"] for s in summaries.values())
        else "reject",
        numerical_certified=False,
        ranking_ready=False,
    )
    body = json_bytes(manifest)
    if stored + len(body) > plan["maximum_stored_bytes"]:
        raise ValueError("evidence size bound exceeded")
    digest = output.put(body, manifest=True)
    output.verify_inventory(
        {("objects", v["sha256"]) for v in objects.values()} | {("manifests", digest)}
    )
    return digest, manifest, dict(wall_seconds=perf_counter() - started, trials=timings)


def read_result(output, digest):
    m = json.loads(output.read(digest, manifest=True))
    parent, cases = fixtures(m["plan"])
    plan = m["plan"]
    if (
        m["plan_sha256"] != PLAN_HASH
        or m["source_sha256"] != source_hash()
        or m["environment"] != environment({"plan_version": 2})
        or m["zlib"] != zlib.ZLIB_RUNTIME_VERSION
        or m["numerical_certified"] is not False
        or m["ranking_ready"] is not False
        or set(m["objects"]) != {f"{i}/{j}" for i in plan["targets"] for j in range(plan["trials"])}
    ):
        raise ValueError("complete saved study identity differs")
    rows = {str(i): [] for i in plan["targets"]}
    for i in plan["targets"]:
        for j in range(plan["trials"]):
            row = previous.decode(output, m["objects"][f"{i}/{j}"])
            validate(row, cases[i], plan, parent, i, j)
            rows[str(i)].append(row)
    summaries = summarize(rows, plan)
    decision = (
        "eligible_for_separate_coverage_design"
        if all(s["feasibility_passed"] for s in summaries.values())
        else "reject"
    )
    if json_bytes(m["summaries"]) != json_bytes(summaries) or m["decision"] != decision:
        raise ValueError("saved complete feasibility decision differs")
    output.verify_inventory(
        {("objects", v["sha256"]) for v in m["objects"].values()} | {("manifests", digest)}
    )
    return m, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "verify", "replay"))
    parser.add_argument("--store", required=True)
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    output = EvidenceStore(args.store, compare=args.command == "replay")
    stops = None
    if args.command == "build":
        if output.root.exists() and any(output.root.iterdir()):
            raise ValueError("new empty study store required")
        plan = json.loads(Path(CONFIG).read_bytes())
        revision = producer_revision()
        output.root.mkdir(parents=True, exist_ok=True)
    else:
        if not args.digest:
            parser.error("saved report hash required")
        m, rows = read_result(output, args.digest)
        if args.command == "verify":
            print(
                json.dumps(
                    dict(report_id=args.digest, semantic_verification=True, decision=m["decision"])
                )
            )
            return
        plan, revision = m["plan"], m["code_revision"]
        stops = {
            f"{r['target']}/{r['trial']}": r["error"]
            for rs in rows.values()
            for r in rs
            if r["status"] == "unattempted"
        }
    digest, m, timings = build(
        output,
        plan,
        revision,
        stops=stops,
        progress=lambda s: print(s, file=sys.stderr, flush=True),
    )
    if args.command == "replay" and digest != args.digest:
        raise ValueError("exact replay differs")
    print(json.dumps(dict(report_id=digest, decision=m["decision"], timings=timings), indent=2))


if __name__ == "__main__":
    main()
