"""Frozen, batched known-answer validation of an unchanged numerical procedure."""

from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import multiprocessing
from pathlib import Path
import re
import socket
from time import perf_counter

from nfl_value.coarse_control_study import kernel_hash
from nfl_value.conditional_cli import environment
from nfl_value.density_holdout import coverage_summary
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.mode_preflight import inputs, summarize, trial, validate_case, validate_plan
from nfl_value.study_blocks import put_case, read_case
from nfl_value.two_level_reference import sampling_hash

PLAN_HASH = "1c2aee6408df522cd0dbc44c6c813c8032b57941f730719f8f85195f00fca04c"
_STATE = None


def require_plan(plan):
    if sha256(json_bytes(plan)) != PLAN_HASH:
        raise ValueError("powered validation differs from frozen design")
    parent = json.loads(Path(plan["parent_plan"]).read_text())
    if sha256(json_bytes(parent)) != plan["parent_plan_sha256"]:
        raise ValueError("powered validation parent plan differs")
    validate_plan(parent)
    return parent


def batch_plan(plan, parent, batch):
    if type(batch) is not int or not 0 <= batch < plan["batches"]:
        raise ValueError("batch outside frozen domain")
    # An execution view, not a new accepted legacy preflight plan. All numerical
    # settings and the old estimator dispatch remain unchanged.
    return {
        **parent,
        "base_seed": plan["base_seed"] + batch,
        "trials": plan["trials_per_batch"],
        "maximum_seconds_total": plan["maximum_seconds_per_batch"],
    }


def compact(record):
    keys = (
        "status",
        "precision_passed",
        "simultaneous_covered",
        "marginal_covered",
        "wrong_endpoints_rejected",
        "bounds",
        "replicate_mass_maximum_share",
    )
    return {k: record[k] for k in keys if k in record}


def decision(records, plan):
    if len(records) != plan["trials_per_case"]:
        raise ValueError("complete requested coverage denominator required")
    if any(r["status"] not in ("complete", "failed", "unattempted") for r in records):
        raise ValueError("unknown confidence construction status")
    result = coverage_summary(records, {**plan, "plan_version": 2})
    return {
        **result,
        "failed": sum(r["status"] == "failed" for r in records),
        "unattempted": sum(r["status"] == "unattempted" for r in records),
        "iid_binomial_interpretation": all(r["status"] != "unattempted" for r in records),
    }


class EvidenceStore(SnapshotStore):
    """Exact recomputation can compare against saved bytes without a second copy."""

    def __init__(self, root, *, compare=False):
        super().__init__(root)
        self.compare = compare
        self.seen = set()

    def put(self, body, *, manifest=False):
        digest = sha256(body)
        if self.compare:
            if self.read(digest, manifest=manifest) != body:
                raise ValueError("recomputed evidence differs from saved bytes")
        else:
            digest = super().put(body, manifest=manifest)
        self.seen.add(("manifests" if manifest else "objects", digest))
        return digest

    def verify_inventory(self, seen):
        expected = {self._path(d, manifest=k == "manifests") for k, d in seen}
        actual = {p for k in ("objects", "manifests") for p in (self.root / k).glob("*")}
        if actual != expected:
            raise ValueError("complete evidence inventory differs from reconstruction")
        if any(p.is_symlink() or not p.is_file() for p in actual):
            raise ValueError("evidence inventory contains a nonregular object")


def forbid_network(*_args, **_kwargs):
    raise OSError("network disabled for known-answer validation")


def _initialize(plan, parent, source):
    global _STATE
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    if kernel_hash() != source:
        raise ValueError("numerical source differs at worker initialization")
    _STATE = (plan, parent, inputs(parent), source)


def run_batch(output, plan, parent, fixtures, target_id, batch):
    p = batch_plan(plan, parent, batch)
    target, initial, truth = fixtures[target_id]
    rows, start = [], perf_counter()
    for j in range(p["trials"]):
        entropy = [p["base_seed"], 0, target_id, j]
        result = (
            dict(status="unattempted", entropy=entropy, error="overall preflight time exhausted")
            if perf_counter() - start > p["maximum_seconds_total"]
            else trial(target, initial, truth, p, entropy, "candidate")
        )
        rows.append(dict(trial=j, **result))
    seconds = perf_counter() - start
    case = dict(
        arm="candidate",
        target=target_id,
        truth=truth,
        initial_sampling_sha256=sampling_hash(initial),
        records=rows,
        decision=summarize(rows, p),
    )
    validate_case(case, initial, truth, p, target=target)
    digest = put_case(output, case)
    return dict(target=target_id, batch=batch, object=digest), [compact(r) for r in rows], seconds


def _worker(job):
    root, compare, target_id, batch = job
    plan, parent, fixtures, source = _STATE
    if kernel_hash() != source:
        raise ValueError("numerical source changed before batch")
    output = EvidenceStore(root, compare=compare)
    entry, records, seconds = run_batch(output, plan, parent, fixtures, target_id, batch)
    if kernel_hash() != source:
        raise ValueError("numerical source changed during batch")
    return entry, records, seconds, output.seen


def header(plan, parent, revision, source):
    if not isinstance(revision, str) or re.fullmatch(r"[0-9a-f]{40}", revision) is None:
        raise ValueError("full producer revision required")
    return dict(
        experiment=plan["experiment"],
        plan=plan,
        plan_sha256=sha256(json_bytes(plan)),
        parent_plan=parent,
        code_revision=revision,
        kernel_sha256=source,
        environment=environment({"plan_version": 2}),
        numerical_certified=False,
        ranking_ready=False,
        nfl_data_used=False,
    )


def keys(plan):
    return [(i, b) for i in plan["known_targets"] for b in range(plan["batches"])]


def build(output, plan, revision, source, *, workers=None, progress=lambda _: None):
    parent = require_plan(plan)
    if kernel_hash() != source:
        raise ValueError("numerical source differs before powered validation")
    count = plan["workers"] if workers is None else workers
    if type(count) is not int or not 1 <= count <= plan["workers"]:
        raise ValueError("worker count exceeds frozen bound")
    base = header(plan, parent, revision, source)
    results, seen, timings = {}, set(), {}
    jobs = [(str(output.root), output.compare, i, b) for i, b in keys(plan)]

    def retain(result):
        entry, records, seconds, touched = result
        key = entry["target"], entry["batch"]
        if key in results:
            raise ValueError("duplicate completed batch")
        results[key] = (entry, records)
        seen.update(touched)
        timings[f"{key[0]}:{key[1]}"] = seconds
        complete = sum(r["status"] == "complete" for r in records)
        progress(
            f"case {key[0]} batch {key[1]}: {complete}/{len(records)} constructions; {len(results)}/{len(jobs)} batches"
        )

    if count == 1:
        _initialize(plan, parent, source)
        for job in jobs:
            retain(_worker(job))
    else:
        with ProcessPoolExecutor(
            max_workers=count,
            mp_context=multiprocessing.get_context("spawn"),
            initializer=_initialize,
            initargs=(plan, parent, source),
        ) as pool:
            for future in as_completed([pool.submit(_worker, job) for job in jobs]):
                retain(future.result())
    summaries = {
        str(i): decision([r for b in range(plan["batches"]) for r in results[i, b][1]], plan)
        for i in plan["known_targets"]
    }
    if kernel_hash() != source:
        raise ValueError("numerical source changed during powered validation")
    manifest = dict(
        base,
        batches=[results[key][0] for key in keys(plan)],
        decisions=summaries,
        known_answer_validation_passed=all(d["passed"] for d in summaries.values()),
    )
    report_id = output.put(json_bytes(manifest), manifest=True)
    seen.update(output.seen)
    output.verify_inventory(seen)
    return report_id, manifest, dict(workers=count, batch_trial_seconds=timings)


def read_manifest(output, report_id):
    m = json.loads(output.read(report_id, manifest=True))
    parent = require_plan(m["plan"])
    base = header(m["plan"], parent, m["code_revision"], kernel_hash())
    if (
        set(m) != set(base) | {"batches", "decisions", "known_answer_validation_passed"}
        or any(json_bytes(m[k]) != json_bytes(v) for k, v in base.items())
        or not isinstance(m["batches"], list)
        or any(set(e) != {"target", "batch", "object"} for e in m["batches"])
        or [(e["target"], e["batch"]) for e in m["batches"]] != keys(m["plan"])
        or type(m["known_answer_validation_passed"]) is not bool
    ):
        raise ValueError("powered manifest, source or complete batch universe differs")
    return m


def validated_batches(output, report_id):
    """Exhaustion, not a partial traversal, verifies all declared decisions."""
    m = read_manifest(output, report_id)
    plan, parent = m["plan"], m["parent_plan"]
    fixtures, records = inputs(parent), {i: [] for i in plan["known_targets"]}
    for entry in m["batches"]:
        i, b = entry["target"], entry["batch"]
        case = read_case(output, entry["object"])
        if case["target"] != i or case["arm"] != "candidate":
            raise ValueError("powered batch index differs from case")
        target, initial, truth = fixtures[i]
        validate_case(case, initial, truth, batch_plan(plan, parent, b), target=target)
        records[i].extend(compact(r) for r in case["records"])
        yield entry, case
    summaries = {str(i): decision(records[i], plan) for i in plan["known_targets"]}
    if json_bytes(summaries) != json_bytes(m["decisions"]) or m[
        "known_answer_validation_passed"
    ] is not all(d["passed"] for d in summaries.values()):
        raise ValueError("powered validation decisions do not reconstruct")
