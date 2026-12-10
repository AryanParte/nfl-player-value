"""Frozen paired full-family allocation experiment with retained failures and exact replay."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
import socket
import subprocess
import sys
from time import perf_counter

import numpy as np

from nfl_value.coarse_control_study import kernel_hash
from nfl_value.component_allocation import component_integrals, pilot_allocation, weighted_total
from nfl_value.conditional_cli import environment
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.tail_controls import tail_proposal
from nfl_value.two_level_reference import combine, sampling_hash
from scripts.family_controls import fit_family, restore_family
from scripts.full_family_allocation import family_pilot, integrate_prefixes
from scripts import cubic_study
from scripts.capacity_study import compact, decide, identity, summarize
from scripts import family_study
from scripts.family_targets import FamilyTarget

PLAN_HASH = "74b7bb4562e282539aa3d72265dccbc7ebee95d465f083f37374bce2d50db2c1"
FILES = ("scripts/full_family_allocation.py", "scripts/allocation_study.py")
_STATE = None


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def require_plan(plan):
    if sha256(json_bytes(plan)) != PLAN_HASH:
        raise ValueError("allocation study differs from frozen design")
    previous = json.loads(Path(plan["cubic_plan"]).read_bytes())
    if (
        sha256(json_bytes(previous)) != plan["cubic_plan_sha256"]
        or cubic_study.source_hash() != plan["cubic_source_sha256"]
        or kernel_hash() != plan["kernel_sha256"]
    ):
        raise ValueError("historical allocation-study dependency differs")
    return cubic_study.require_plan(previous)


def execution_plan(parent, n, plan):
    return {
        **family_study.execution_plan(parent, n),
        "maximum_seconds_per_trial": plan["maximum_seconds_per_shared_trial"],
        "maximum_target_evaluations": plan["maximum_shared_target_evaluations"],
    }


def producer_revision():
    dirty = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--untracked-files=all",
            "--",
            *FILES,
            "config/family-allocation-v1.json",
            "docs/FAMILY_ALLOCATION_DESIGN.md",
        ],
        text=True,
    )
    if dirty.strip():
        raise ValueError("commit new producer and frozen policy before execution")
    cubic_study.producer_revision()
    return committed_revision()


def fixture(index, plan, family, parent):
    if index in plan["consumed_geometries"]:
        previous = json.loads(Path(plan["cubic_plan"]).read_bytes())
        return cubic_study.fixture(index, previous, family, parent)
    target = FamilyTarget(plan["new_targets"][str(index)], family["family"])
    truths = target.exact()
    return target, tail_proposal(), truths, target.masses.tolist(), target.integrand(truths)


def trial(target, initial, truths, masses, function, plan, parent, target_id, trial_id):
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(parent, n, plan)
    record = dict(status="failed", **identity(plan, target_id, trial_id))
    entropy, fitting = record["entropy"], record["fitting_entropy"]
    work, timings, stage = Work(p), {}, "proposal"

    def fine(x, q):
        work.charge("fine_evaluation", len(x))
        return np.asarray(function(x, q))

    def coarse(x, q):
        work.charge("coarse_evaluation", len(x))
        return np.asarray(function(x, q)) * (
            1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1))[:, None]
        )

    def density(x):
        return target.logpdf(x) + np.log1p(p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))

    started = perf_counter()
    try:
        sampling = fit_protective_mixture(density, initial, entropy=fitting, plan=p, work=work)
        record["geometry"] = sampling.diagnostics
        timings[stage], stage, checkpoint = perf_counter() - started, "fit", perf_counter()
        fitted = fit_family(
            coarse,
            sampling,
            entropy=[*fitting, 2],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            arm="full_family",
        )
        record["fit"] = fitted.record()
        timings[stage], stage, checkpoint = perf_counter() - checkpoint, "pilot", perf_counter()
        parts = sampling.components("stabilized-mixture")
        weights = [part[0] for part in parts]
        pilot = component_integrals(
            coarse,
            sampling,
            entropy=[*fitting, 30],
            replicates=p["allocation_replicates"],
            counts=[p["allocation_component_nodes"]] * len(parts),
            fitted=fitted,
        )
        baseline = pilot_allocation(
            pilot["plain_components"], pilot["controlled_components"], weights, p
        )
        full = family_pilot(
            pilot["plain_components"], pilot["controlled_components"], weights, p, n, blocks
        )
        allocations = {
            "selected8": baseline["counts"],
            **{v: r["counts"] for v, r in full["rules"].items()},
        }
        standalone = work.record()["total"] + p["replicates"] * (
            p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"]
        )
        if standalone > parent["maximum_target_evaluations"]:
            raise ValueError("standalone per-method target budget exhausted")
        record["standalone_target_evaluations_per_method"] = standalone
        record["components"] = dict(
            sampling_sha256=sampling_hash(sampling),
            mixture_masses=weights,
            pilot_entropy=[*fitting, 30],
            coarse_entropy=[*entropy, 0],
            correction_entropy=[*entropy, 1],
            pilot_plain=pilot["plain_components"].tolist(),
            pilot_controlled=pilot["controlled_components"].tolist(),
            baseline_allocation=baseline,
            family_allocation=full,
            allocations=allocations,
        )
        timings[stage], stage, checkpoint = (
            perf_counter() - checkpoint,
            "evaluation",
            perf_counter(),
        )
        evaluated = integrate_prefixes(
            coarse,
            sampling,
            entropy=[*entropy, 0],
            replicates=p["replicates"],
            allocations=allocations,
            fitted=fitted,
        )
        correction = component_integrals(
            lambda x, q: fine(x, q) - coarse(x, q),
            sampling,
            entropy=[*entropy, 1],
            replicates=p["replicates"],
            counts=[p["correction_nodes_per_replicate"] // len(parts)] * len(parts),
        )
        record.update(
            correction=correction["plain"].tolist(),
            plain_coarse={v: a.tolist() for v, a in evaluated["plain"].items()},
            coarse={v: a.tolist() for v, a in evaluated["controlled"].items()},
        )
        record["components"].update(
            maximum_counts=evaluated["maximum_counts"],
            coarse_components={
                v: a.tolist() for v, a in evaluated["controlled_components"].items()
            },
            plain_components={v: a.tolist() for v, a in evaluated["plain_components"].items()},
            correction_components=correction["plain_components"].tolist(),
        )
        timings[stage], stage = perf_counter() - checkpoint, "assessment"
        record["assessments"] = {
            v: family_study.assess(combine(record["coarse"][v], record["correction"]), n, masses)
            for v in plan["variants"]
        }
        record["plain_assessments"] = {
            v: family_study.plain_diagnostic(
                combine(record["plain_coarse"][v], record["correction"]), n, masses
            )
            for v in plan["variants"]
        }
        if perf_counter() - started > plan["maximum_seconds_per_shared_trial"]:
            raise ValueError("per-trial time budget exhausted")
        record["status"] = "complete"
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
        record.update(error=str(exc), failed_stage=stage)
    record.update(work=work.record(), fit_trace=work.trace)
    timings.update(total=perf_counter() - started)
    return record, timings


def validate_record(record, initial, truths, masses, plan, parent, target_id, trial_id):
    n, blocks = len(truths[0]["mean"]), len(truths)
    p, width = execution_plan(parent, n, plan), blocks * (1 + 4 * n)
    if any(record[k] != v for k, v in identity(plan, target_id, trial_id).items()) or record[
        "status"
    ] not in ("complete", "failed", "unattempted"):
        raise ValueError("shared construction identity differs")
    if record["status"] == "unattempted":
        if record.get("error") != "aggregate time limit":
            raise ValueError("unexplained unattempted construction")
        return
    work = record["work"]
    if (
        any(type(x) is not int or x < 1 for x in work["counts"].values())
        or type(work["total"]) is not int
        or work["total"] != sum(work["counts"].values())
        or not 0 <= work["total"] <= p["maximum_target_evaluations"]
    ):
        raise ValueError("invalid shared target-work accounting")
    if record["status"] == "failed":
        if not record.get("error") or not record.get("failed_stage"):
            raise ValueError("failure lacks stage and reason")
        return
    sampling = restore_protective_mixture(record["geometry"], initial, p)
    restore_family(
        record["fit"],
        sampling,
        entropy=[*record["fitting_entropy"], 2],
        plan=p,
        settings=plan,
        contrasts=n,
        blocks=blocks,
        width=width,
    )
    e = record["components"]
    weights = [part[0] for part in sampling.components("stabilized-mixture")]
    if (
        e["sampling_sha256"] != sampling_hash(sampling)
        or e["mixture_masses"] != weights
        or e["pilot_entropy"] != [*record["fitting_entropy"], 30]
        or e["coarse_entropy"] != [*record["entropy"], 0]
        or e["correction_entropy"] != [*record["entropy"], 1]
    ):
        raise ValueError("allocation or evaluation domains differ")
    for key in ("pilot_plain", "pilot_controlled"):
        if np.asarray(e[key]).shape != (p["allocation_replicates"], len(weights), width):
            raise ValueError("pilot family differs")
    baseline = pilot_allocation(e["pilot_plain"], e["pilot_controlled"], weights, p)
    full = family_pilot(e["pilot_plain"], e["pilot_controlled"], weights, p, n, blocks)
    allocations = {
        "selected8": baseline["counts"],
        **{v: r["counts"] for v, r in full["rules"].items()},
    }
    maximum = np.max(list(allocations.values()), axis=0).tolist()
    if (
        json_bytes(baseline) != json_bytes(e["baseline_allocation"])
        or json_bytes(full) != json_bytes(e["family_allocation"])
        or allocations != e["allocations"]
        or maximum != e["maximum_counts"]
    ):
        raise ValueError("independent full-family allocations do not reconstruct")
    if set(allocations) != set(plan["variants"]):
        raise ValueError("complete allocation variants required")
    coarse = (
        p["training_nodes"]
        + p["allocation_replicates"] * p["allocation_component_nodes"] * len(weights)
        + p["replicates"] * (sum(maximum) + p["correction_nodes_per_replicate"])
    )
    standalone = work["total"] - p["replicates"] * (sum(maximum) - p["nodes_per_replicate"])
    if (
        work["counts"].get("coarse_evaluation") != coarse
        or work["counts"].get("fine_evaluation")
        != p["replicates"] * p["correction_nodes_per_replicate"]
        or type(record["standalone_target_evaluations_per_method"]) is not int
        or record["standalone_target_evaluations_per_method"] != standalone
        or standalone > parent["maximum_target_evaluations"]
    ):
        raise ValueError("prefix-union or standalone target-work accounting differs")
    raw = np.asarray(e["correction_components"], float)
    if raw.shape != (p["replicates"], len(weights), width) or json_bytes(
        weighted_total(raw, weights).tolist()
    ) != json_bytes(record["correction"]):
        raise ValueError("correction component conservation differs")
    for field in ("coarse", "plain_coarse", "assessments", "plain_assessments"):
        if set(record[field]) != set(plan["variants"]):
            raise ValueError("complete paired outcome family required")
    for variant in plan["variants"]:
        for key, out in (("plain_components", "plain_coarse"), ("coarse_components", "coarse")):
            raw = np.asarray(e[key][variant], float)
            if raw.shape != (p["replicates"], len(weights), width) or json_bytes(
                weighted_total(raw, weights).tolist()
            ) != json_bytes(record[out][variant]):
                raise ValueError("weighted component conservation differs")
        for field, output, evaluator in (
            ("assessments", "coarse", family_study.assess),
            ("plain_assessments", "plain_coarse", family_study.plain_diagnostic),
        ):
            calculated = evaluator(
                combine(record[output][variant], record["correction"]), n, masses
            )
            if json_bytes(calculated) != json_bytes(record[field][variant]):
                raise ValueError("paired numerical assessment does not reconstruct")


def initialize(plan, source):
    global _STATE
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    family, parent = require_plan(plan)
    if source_hash() != source:
        raise ValueError("new allocation producer differs at worker start")
    _STATE = (plan, parent, {i: fixture(i, plan, family, parent) for i in plan["targets"]})


def worker(job):
    target_id, trial_id, deadline = job
    plan, parent, fixtures = _STATE
    target, initial, truths, masses, function = fixtures[target_id]
    if perf_counter() >= deadline:
        record = dict(
            status="unattempted",
            error="aggregate time limit",
            **identity(plan, target_id, trial_id),
        )
        timings = {}
    else:
        record, timings = trial(
            target, initial, truths, masses, function, plan, parent, target_id, trial_id
        )
    validate_record(record, initial, truths, masses, plan, parent, target_id, trial_id)
    return dict(
        target=target_id, trial=trial_id, truths=truths, masses=masses, record=record
    ), timings


def build(output, plan, revision, *, progress=lambda _: None):
    require_plan(plan)
    source, start = source_hash(), perf_counter()
    deadline = start + plan["maximum_seconds_total"]
    saved, timings = {}, {}
    records = {str(i): [] for i in plan["targets"]}
    jobs = [(i, j, deadline) for i in plan["targets"] for j in range(plan["trials"])]
    with ProcessPoolExecutor(
        max_workers=plan["workers"],
        mp_context=multiprocessing.get_context("spawn"),
        initializer=initialize,
        initargs=(plan, source),
    ) as pool:
        pending = {pool.submit(worker, job): job[:2] for job in jobs}
        for future in as_completed(pending):
            result, timing = future.result()
            del pending[future]
            key = f"{result['target']}/{result['trial']}"
            saved[key] = output.put(json_bytes(result))
            records[str(result["target"])].append(compact(result["record"]))
            timings[key] = timing
            progress(f"{len(saved)}/{len(jobs)} shared trials: {key} {result['record']['status']}")
    summaries = summarize(records, plan)
    manifest = dict(
        experiment=plan["experiment"],
        plan=plan,
        plan_sha256=PLAN_HASH,
        code_revision=revision,
        kernel_sha256=kernel_hash(),
        source_sha256=source,
        family_source_sha256=family_study.source_hash(),
        cubic_source_sha256=cubic_study.source_hash(),
        environment=environment({"plan_version": 2}),
        objects=saved,
        summaries=summaries,
        decision=decide(summaries, plan),
        numerical_certified=False,
        ranking_ready=False,
    )
    digest = output.put(json_bytes(manifest), manifest=True)
    output.verify_inventory({("objects", d) for d in saved.values()} | {("manifests", digest)})
    return digest, manifest, dict(trials=timings, wall_seconds=perf_counter() - start)


def read_result(output, digest, progress=lambda _: None):
    m = json.loads(output.read(digest, manifest=True))
    plan = m["plan"]
    family, parent = require_plan(plan)
    if (
        m["experiment"] != plan["experiment"]
        or m["plan_sha256"] != PLAN_HASH
        or m["source_sha256"] != source_hash()
        or m["kernel_sha256"] != kernel_hash()
        or m["family_source_sha256"] != family_study.source_hash()
        or m["cubic_source_sha256"] != cubic_study.source_hash()
        or m["environment"] != environment({"plan_version": 2})
        or m["numerical_certified"] is not False
        or m["ranking_ready"] is not False
    ):
        raise ValueError("saved allocation study identity differs")
    wanted = {f"{i}/{j}" for i in plan["targets"] for j in range(plan["trials"])}
    if set(m["objects"]) != wanted:
        raise ValueError("complete shared-construction universe required")
    records = {str(i): [] for i in plan["targets"]}
    for i in plan["targets"]:
        _, initial, truths, masses, _ = fixture(i, plan, family, parent)
        for j in range(plan["trials"]):
            key = f"{i}/{j}"
            obj = json.loads(output.read(m["objects"][key]))
            if (
                obj["target"] != i
                or obj["trial"] != j
                or obj["truths"] != truths
                or obj["masses"] != masses
            ):
                raise ValueError("shared truth or identity differs")
            validate_record(obj["record"], initial, truths, masses, plan, parent, i, j)
            records[str(i)].append(compact(obj["record"]))
            progress(f"verified {key}")
    summaries = summarize(records, plan)
    if json_bytes(m["summaries"]) != json_bytes(summaries) or m["decision"] != decide(
        summaries, plan
    ):
        raise ValueError("full paired-study decision does not reconstruct")
    output.verify_inventory(
        {("objects", d) for d in m["objects"].values()} | {("manifests", digest)}
    )
    return m, records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--plan", type=Path, default=Path("config/family-allocation-v1.json"))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("verify").add_argument("report_id")
    sub.add_parser("replay").add_argument("report_id")
    args = parser.parse_args(argv)
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    output = EvidenceStore(args.store, compare=args.command == "replay")
    progress = lambda message: print(message, file=sys.stderr, flush=True)
    try:
        if args.command == "build":
            if args.store.exists() and any(args.store.iterdir()):
                raise ValueError("new empty store required; preserve previous attempts")
            plan, revision = json.loads(args.plan.read_bytes()), producer_revision()
        else:
            m, _ = read_result(output, args.report_id, progress)
            if args.command == "verify":
                print(
                    json.dumps(
                        dict(
                            report_id=args.report_id,
                            semantic_verification=True,
                            decision=m["decision"],
                        ),
                        indent=2,
                    )
                )
                return 0
            plan, revision = m["plan"], m["code_revision"]
        digest, result, timings = build(output, plan, revision, progress=progress)
        if args.command == "replay" and (
            digest != args.report_id or json_bytes(result) != json_bytes(m)
        ):
            raise ValueError("complete paired study does not reproduce exactly")
        print(
            json.dumps(
                dict(
                    report_id=digest,
                    summaries=result["summaries"],
                    decision=result["decision"],
                    exact_reconstruction=args.command == "replay",
                    timings=timings,
                ),
                indent=2,
            )
        )
        return 0
    except (ValueError, KeyError, TypeError, OSError, np.linalg.LinAlgError) as exc:
        print(f"Allocation study failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
