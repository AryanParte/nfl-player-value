"""Frozen fixed-work comparison; lossless compact evidence and independent arm failures."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from time import perf_counter
import zlib

import numpy as np

from nfl_value.component_allocation import component_integrals, pilot_allocation
from nfl_value.conditional_cli import environment
from nfl_value.control_variates import METHOD
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.tail_controls import tail_proposal
from nfl_value.two_level_reference import combine, sampling_hash
from scripts import allocation_study, conditional_axis_study, family_study
from scripts.capacity_study import decide, identity
from scripts.family_controls import fit_family, restore_family
from scripts.family_targets import FamilyTarget
from scripts.inner_residual import integrate

PLAN_HASH = "e36ba43da4a476d3a917e79cd5adbcf8d336fd5dd3238d14b3b3d8cab0e125df"
FILES = ("scripts/inner_residual.py", "scripts/inner_residual_study.py")
CONFIG = "config/inner-residual-v1.json"
MAX_LOGICAL_BYTES = 32 * 1024 * 1024
# zlib's worst-case overhead is far smaller than 1 MiB at this input bound.
MAX_RECORD_BYTES = MAX_LOGICAL_BYTES + 1024 * 1024
MANIFEST_RESERVE = 2 * 1024 * 1024
_STATE = None


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def require_plan(plan):
    parent = json.loads(Path(plan["parent_plan"]).read_bytes())
    if (
        sha256(json_bytes(plan)) != PLAN_HASH
        or sha256(json_bytes(parent)) != plan["parent_sha256"]
        or conditional_axis_study.source_hash() != plan["parent_source_sha256"]
    ):
        raise ValueError("frozen residual design or numerical dependencies differ")
    return conditional_axis_study.require_plan(parent)


def producer_revision():
    if subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--untracked-files=all",
            "--",
            *FILES,
            CONFIG,
            "docs/INNER_RESIDUAL_DESIGN.md",
        ],
        text=True,
    ).strip():
        raise ValueError("commit numerical producer and design before evaluation")
    conditional_axis_study.producer_revision()
    return committed_revision()


def encode(value):
    body = json_bytes(value)
    if len(body) > MAX_LOGICAL_BYTES:
        raise ValueError("logical evidence record exceeds bounded size")
    compressed = zlib.compress(body, level=6)
    if len(compressed) > MAX_RECORD_BYTES:
        raise ValueError("compressed evidence record exceeds bounded size")
    return compressed, sha256(body), len(body)


def decode(store, entry):
    if (
        set(entry) != {"sha256", "logical_sha256", "logical_bytes"}
        or type(entry["logical_bytes"]) is not int
        or not 0 < entry["logical_bytes"] <= MAX_LOGICAL_BYTES
    ):
        raise ValueError("invalid lossless evidence identity")
    inflater = zlib.decompressobj()
    try:
        body = inflater.decompress(store.read(entry["sha256"]), entry["logical_bytes"] + 1)
    except zlib.error as error:
        raise ValueError("invalid compressed evidence") from error
    if (
        not inflater.eof
        or inflater.unused_data
        or inflater.unconsumed_tail
        or len(body) != entry["logical_bytes"]
        or sha256(body) != entry["logical_sha256"]
    ):
        raise ValueError("compressed/logical evidence is corrupt or incomplete")
    value = json.loads(body)
    if json_bytes(value) != body:
        raise ValueError("logical evidence is not canonical JSON")
    return value


def fixture(index, plan, previous, family, parent):
    if index in plan["consumed_geometries"]:
        return allocation_study.fixture(index, previous, family, parent)
    if index not in plan["new_geometries"]:
        raise ValueError("unknown frozen geometry")
    target = FamilyTarget(plan["new_targets"][str(index)], family["family"])
    truths = target.exact()
    return target, tail_proposal(), truths, target.masses.tolist(), target.integrand(truths)


def truth_check(target, truths, plan):
    errors = [
        abs(target.cdf(value, b, j, reverse=True) - probability)
        for b, truth in enumerate(truths)
        for label, probability in (("low", 0.025), ("high", 0.975))
        for j, value in enumerate(truth[label])
    ]
    if not np.isfinite(errors).all() or max(errors) > plan["truth_check_tolerance"]:
        raise ValueError("known endpoint reference does not verify by reversed conditioning")
    return dict(maximum_error=max(errors), errors=errors)


def execution_plan(parent, n, plan):
    return {
        **family_study.execution_plan(parent, n),
        "maximum_seconds_per_trial": plan["maximum_seconds_per_shared_trial"],
        "maximum_target_evaluations": plan["maximum_shared_target_evaluations"],
    }


def assess_arm(raw, n, masses):
    try:
        return dict(status="complete", **family_study.assess(raw, n, masses))
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
        return dict(status="failed", error=str(error))


def trial(target, initial, truths, masses, function, plan, parent, target_id, trial_id):
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(parent, n, plan)
    row = dict(status="failed", **identity(plan, target_id, trial_id), assessments={}, coarse={})
    entropy, fitting = row["entropy"], row["fitting_entropy"]
    work, started, stage = Work(p), perf_counter(), "proposal"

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

    try:
        sampling = fit_protective_mixture(density, initial, entropy=fitting, plan=p, work=work)
        row["geometry"], stage = sampling.diagnostics, "controls"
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
        row["fit"], stage = fitted.record(), "pilot"
        weights = [part[0] for part in sampling.components(METHOD)]
        pilot = component_integrals(
            coarse,
            sampling,
            entropy=[*fitting, 30],
            replicates=p["allocation_replicates"],
            counts=[p["allocation_component_nodes"]] * len(weights),
            fitted=fitted,
        )
        allocation = pilot_allocation(
            pilot["plain_components"], pilot["controlled_components"], weights, p
        )
        counts = allocation["counts"]
        cost = plan["anchors"] + 1
        if any(n % cost for n in counts):
            raise ValueError("candidate changes component target work")
        standalone = work.total + p["replicates"] * (
            p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"]
        )
        if standalone > plan["maximum_standalone_target_evaluations"]:
            raise ValueError("standalone method work exceeds frozen budget")
        row.update(
            sampling_sha256=sampling_hash(sampling),
            mixture_masses=weights,
            pilot_plain=pilot["plain_components"].tolist(),
            pilot_controlled=pilot["controlled_components"].tolist(),
            allocation=allocation,
            outer_counts=[n // cost for n in counts],
            standalone_target_calls=standalone,
        )
        stage = "baseline"
        baseline = component_integrals(
            coarse,
            sampling,
            entropy=[*entropy, 0],
            replicates=p["replicates"],
            counts=counts,
            fitted=fitted,
        )
        row["coarse"]["selected8"] = baseline["controlled"].tolist()
        stage = "correction"
        correction = component_integrals(
            lambda x, q: fine(x, q) - coarse(x, q),
            sampling,
            entropy=[*entropy, 1],
            replicates=p["replicates"],
            counts=[p["correction_nodes_per_replicate"] // len(weights)] * len(weights),
        )
        row["correction"] = correction["plain"].tolist()
        row["assessments"]["selected8"] = assess_arm(
            combine(row["coarse"]["selected8"], row["correction"]), n, masses
        )
        stage = "inner_residual"
        result = integrate(
            coarse,
            sampling,
            axis=plan["axis"],
            anchors=plan["anchors"],
            counts=row["outer_counts"],
            replicates=p["replicates"],
            entropy=[*entropy, 2],
            fitted=fitted,
        )
        row.update(
            anchor=result["anchor"].tolist(),
            residual=result["residual"].tolist(),
            candidate_target_calls=result["target_evaluations"],
        )
        row["coarse"]["inner_residual"] = result["coarse"].tolist()
        row["assessments"]["inner_residual"] = assess_arm(
            combine(result["coarse"], row["correction"]), n, masses
        )
        if perf_counter() - started > plan["maximum_seconds_per_shared_trial"]:
            raise ValueError("shared trial time limit")
        row["status"] = "complete"
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
        row.update(error=str(error), failed_stage=stage)
    row["work"] = work.record()
    return row, dict(seconds=perf_counter() - started)


def validate_record(row, initial, truths, masses, plan, parent, target_id, trial_id):
    if any(row.get(k) != v for k, v in identity(plan, target_id, trial_id).items()) or row[
        "status"
    ] not in ("complete", "failed", "unattempted"):
        raise ValueError("construction identity or status differs")
    if row["status"] == "unattempted":
        if row.get("error") not in ("aggregate time limit", "storage limit"):
            raise ValueError("unexplained unattempted construction")
        if set(row) != set(identity(plan, target_id, trial_id)) | {"status", "error"}:
            raise ValueError("unattempted outcome cannot hide attempted work")
        return
    work = row["work"]
    if (
        work["total"] != sum(work["counts"].values())
        or not 0 <= work["total"] <= plan["maximum_shared_target_evaluations"]
        or any(type(v) is not int or v < 1 for v in work["counts"].values())
    ):
        raise ValueError("invalid complete target-work accounting")
    if row["status"] == "failed" and not (row.get("error") and row.get("failed_stage")):
        raise ValueError("missing retained failure diagnosis")
    n, blocks = len(truths[0]["mean"]), len(truths)
    p, width = execution_plan(parent, n, plan), blocks * (1 + 4 * n)
    if "allocation" in row:
        sampling = restore_protective_mixture(row["geometry"], initial, p)
        restore_family(
            row["fit"],
            sampling,
            entropy=[*row["fitting_entropy"], 2],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            width=width,
        )
        weights = [part[0] for part in sampling.components(METHOD)]
        if row["sampling_sha256"] != sampling_hash(sampling) or row["mixture_masses"] != weights:
            raise ValueError("full proposal identity differs")
        allocation = pilot_allocation(row["pilot_plain"], row["pilot_controlled"], weights, p)
        if allocation != row["allocation"] or row["outer_counts"] != [
            n // (plan["anchors"] + 1) for n in allocation["counts"]
        ]:
            raise ValueError("allocation or candidate work differs")
    if row["status"] == "complete":
        expected_coarse = (
            p["training_nodes"]
            + p["allocation_replicates"] * p["allocation_component_nodes"] * 8
            + p["replicates"] * (2 * p["nodes_per_replicate"] + p["correction_nodes_per_replicate"])
        )
        if (
            work["counts"].get("coarse_evaluation") != expected_coarse
            or work["counts"].get("fine_evaluation")
            != p["replicates"] * p["correction_nodes_per_replicate"]
            or row["candidate_target_calls"] != p["replicates"] * p["nodes_per_replicate"]
        ):
            raise ValueError("omitted or duplicated target calls")
        if (
            row["standalone_target_calls"] != work["total"] - row["candidate_target_calls"]
            or row["standalone_target_calls"] > plan["maximum_standalone_target_evaluations"]
        ):
            raise ValueError("standalone method exceeds budget or miscounts shared work")
        if set(row["assessments"]) != set(plan["variants"]):
            raise ValueError("missing arm including failed confidence constructions")
        total = np.asarray(row["anchor"]) + np.asarray(row["residual"])
        if json_bytes(total.tolist()) != json_bytes(row["coarse"]["inner_residual"]):
            raise ValueError("anchor plus residual conservation differs")
    for arm, observed in row.get("assessments", {}).items():
        if arm not in plan["variants"]:
            raise ValueError("unknown arm")
        for values in (row["coarse"][arm], row["correction"]):
            if (
                np.asarray(values).shape != (p["replicates"], width)
                or not np.isfinite(values).all()
            ):
                raise ValueError("complete finite replicate family required")
        calculated = assess_arm(combine(row["coarse"][arm], row["correction"]), n, masses)
        if json_bytes(calculated) != json_bytes(observed):
            raise ValueError("independent arm assessment does not reconstruct")


def summarize(records, plan):
    result = {}
    for target in plan["targets"]:
        rows = sorted(records[str(target)], key=lambda r: r["trial"])
        for variant in plan["variants"]:
            adapted = []
            for row in rows:
                assessed = row.get("assessments", {}).get(variant)
                status = assessed["status"] if assessed else row["status"]
                if row["status"] == "failed" and row.get("failed_stage") == variant:
                    # A numerical assessment cannot undo a later work/time stop.
                    # Preserve the earlier comparator's independently valid result.
                    status = "failed"
                if status == "complete" and assessed is None:
                    raise ValueError("complete construction lacks arm assessment")
                adapted.append(
                    dict(
                        trial=row["trial"],
                        status=status,
                        **({"assessment": assessed} if status == "complete" else {}),
                    )
                )
            result[f"{variant}/{target}"] = family_study.summarize(adapted, plan, 75)
    return result


def compact(row):
    return {
        k: row[k]
        for k in ("trial", "status", "assessments", "error", "failed_stage", "work")
        if k in row
    }


def initialize(plan, source):
    global _STATE
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    previous, family, parent = require_plan(plan)
    if source != source_hash():
        raise ValueError("worker numerical source differs")
    fixtures = {i: fixture(i, plan, previous, family, parent) for i in plan["targets"]}
    checks = {i: truth_check(value[0], value[2], plan) for i, value in fixtures.items()}
    _STATE = plan, parent, fixtures, checks


def unattempted_object(plan, i, j, reason):
    return dict(
        target=i,
        trial=j,
        record=dict(status="unattempted", error=reason, **identity(plan, i, j)),
    )


def worker(job):
    i, j, deadline, saved_stop = job
    plan, parent, fixtures, checks = _STATE
    if saved_stop or perf_counter() >= deadline:
        return unattempted_object(plan, i, j, saved_stop or "aggregate time limit"), {}
    target, initial, truths, masses, function = fixtures[i]
    row, timing = trial(target, initial, truths, masses, function, plan, parent, i, j)
    validate_record(row, initial, truths, masses, plan, parent, i, j)
    return dict(
        target=i, trial=j, truths=truths, masses=masses, truth_check=checks[i], record=row
    ), timing


def storage_ready(output, plan, stored, in_flight):
    if output.compare:
        return True
    reserve = MANIFEST_RESERVE + 1024 * len(plan["targets"]) * plan["trials"]
    required = in_flight * MAX_RECORD_BYTES + reserve
    return (
        stored + required <= plan["maximum_stored_bytes"]
        and shutil.disk_usage(output.root).free - required >= plan["minimum_free_bytes"]
    )


def replay_stops(output, manifest):
    # Only unattempted identities may be skipped. Every attempted outcome is
    # recomputed; replay must never add trials to a resource-stopped study.
    return {
        key: obj["record"]["error"]
        for key, entry in manifest["objects"].items()
        if (obj := decode(output, entry))["record"]["status"] == "unattempted"
    }


def build(output, plan, revision, progress=lambda _: None, *, stops=None):
    require_plan(plan)
    if stops and not output.compare:
        raise ValueError("saved resource stops are only valid for read-only replay")
    start, source = perf_counter(), source_hash()
    saved, timings, records = {}, {}, {str(i): [] for i in plan["targets"]}
    jobs = [
        (i, j, start + plan["maximum_seconds_total"], (stops or {}).get(f"{i}/{j}"))
        for i in plan["targets"]
        for j in range(plan["trials"])
    ]
    stored = 0
    # Only two jobs are queued at a time: a storage stop cannot silently run the rest.
    with ProcessPoolExecutor(
        max_workers=plan["workers"],
        mp_context=multiprocessing.get_context("spawn"),
        initializer=initialize,
        initargs=(plan, source),
    ) as pool:
        iterator = iter(jobs)
        pending = {}
        for _ in range(min(plan["workers"], len(jobs))):
            if storage_ready(output, plan, stored, len(pending) + 1):
                job = next(iterator)
                pending[pool.submit(worker, job)] = job
        while pending:
            future = next(as_completed(pending))
            pending.pop(future)
            obj, timing = future.result()
            body, logical, size = encode(obj)
            if not output.compare and (
                stored + len(body) > plan["maximum_stored_bytes"]
                or shutil.disk_usage(output.root).free - len(body) < plan["minimum_free_bytes"]
            ):
                # Completed evaluations must not be relabeled unattempted or discarded.
                raise OSError(
                    "storage reserve exhausted while retaining completed evidence; preserve this partial store"
                )
            key = f"{obj['target']}/{obj['trial']}"
            saved[key] = dict(sha256=output.put(body), logical_sha256=logical, logical_bytes=size)
            stored += len(body)
            records[str(obj["target"])].append(compact(obj["record"]))
            timings[key] = timing
            progress(
                f"{len(saved)}/{len(jobs)} shared constructions: {key} {obj['record']['status']}"
            )
            storage_stop = not storage_ready(output, plan, stored, len(pending) + 1)
            following = next(iterator, None) if not storage_stop else None
            if following is not None:
                pending[pool.submit(worker, following)] = following
        for i, j, _, _ in iterator:
            obj = unattempted_object(plan, i, j, "storage limit")
            body, logical, size = encode(obj)
            if not output.compare and (
                stored + len(body) > plan["maximum_stored_bytes"]
                or shutil.disk_usage(output.root).free - len(body) < plan["minimum_free_bytes"]
            ):
                raise OSError("cannot retain resource-stop metadata without violating disk reserve")
            saved[f"{i}/{j}"] = dict(
                sha256=output.put(body), logical_sha256=logical, logical_bytes=size
            )
            stored += len(body)
            records[str(i)].append(compact(obj["record"]))
    summaries = summarize(records, plan)
    manifest = dict(
        experiment=plan["experiment"],
        plan=plan,
        plan_sha256=PLAN_HASH,
        code_revision=revision,
        source_sha256=source,
        environment=environment({"plan_version": 2}),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        codec="zlib-canonical-json-v1",
        objects=saved,
        summaries=summaries,
        decision=decide(summaries, plan),
        numerical_certified=False,
        ranking_ready=False,
    )
    body = json_bytes(manifest)
    if len(body) > MANIFEST_RESERVE or stored + len(body) > plan["maximum_stored_bytes"]:
        raise ValueError("bounded manifest or total evidence size exceeded")
    if (
        not output.compare
        and shutil.disk_usage(output.root).free - len(body) < plan["minimum_free_bytes"]
    ):
        raise OSError("cannot retain manifest without violating disk reserve")
    digest = output.put(body, manifest=True)
    output.verify_inventory(
        {("objects", e["sha256"]) for e in saved.values()} | {("manifests", digest)}
    )
    return digest, manifest, dict(wall_seconds=perf_counter() - start, trials=timings)


def read_result(output, digest, progress=lambda _: None):
    m = json.loads(output.read(digest, manifest=True))
    plan = m["plan"]
    previous, family, parent = require_plan(plan)
    if (
        m["plan_sha256"] != PLAN_HASH
        or m["source_sha256"] != source_hash()
        or m["environment"] != environment({"plan_version": 2})
        or m["zlib"] != zlib.ZLIB_RUNTIME_VERSION
        or m["codec"] != "zlib-canonical-json-v1"
        or m["numerical_certified"] is not False
        or m["ranking_ready"] is not False
    ):
        raise ValueError("saved residual-study identity differs")
    wanted = {f"{i}/{j}" for i in plan["targets"] for j in range(plan["trials"])}
    if set(m["objects"]) != wanted:
        raise ValueError("complete construction universe required")
    records = {str(i): [] for i in plan["targets"]}
    for i in plan["targets"]:
        target, initial, truths, masses, _ = fixture(i, plan, previous, family, parent)
        checks = truth_check(target, truths, plan)
        for j in range(plan["trials"]):
            obj = decode(output, m["objects"][f"{i}/{j}"])
            if obj["target"] != i or obj["trial"] != j:
                raise ValueError("object identity differs")
            if obj["record"]["status"] != "unattempted":
                if (
                    obj["truths"] != truths
                    or obj["masses"] != masses
                    or obj["truth_check"] != checks
                ):
                    raise ValueError("known answers differ")
            validate_record(obj["record"], initial, truths, masses, plan, parent, i, j)
            records[str(i)].append(compact(obj["record"]))
            progress(f"verified {i}/{j}")
    summaries = summarize(records, plan)
    if (
        json_bytes(summaries) != json_bytes(m["summaries"])
        or decide(summaries, plan) != m["decision"]
    ):
        raise ValueError("complete paired decision does not reconstruct")
    output.verify_inventory(
        {("objects", e["sha256"]) for e in m["objects"].values()} | {("manifests", digest)}
    )
    return m, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("command", choices=("build", "verify", "replay"))
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    output = EvidenceStore(args.store, compare=args.command == "replay")
    progress = lambda s: print(s, file=sys.stderr, flush=True)
    if args.command == "build":
        if output.root.exists() and any(output.root.iterdir()):
            raise ValueError("new empty study store required")
        plan = json.loads(Path(CONFIG).read_bytes())
        revision = producer_revision()
        output.root.mkdir(parents=True, exist_ok=True)
    else:
        if not args.digest:
            parser.error("saved report hash required")
        m, _ = read_result(output, args.digest, progress)
        if args.command == "verify":
            print(
                json.dumps(
                    dict(report_id=args.digest, semantic_verification=True, decision=m["decision"])
                )
            )
            return
        plan, revision = m["plan"], m["code_revision"]
    digest, result, timings = build(
        output,
        plan,
        revision,
        progress,
        stops=replay_stops(output, m) if args.command == "replay" else None,
    )
    if args.command == "replay" and digest != args.digest:
        raise ValueError("exact reconstruction differs")
    print(
        json.dumps(dict(report_id=digest, decision=result["decision"], timings=timings), indent=2)
    )


if __name__ == "__main__":
    main()
