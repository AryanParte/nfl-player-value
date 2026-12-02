"""Source-bound orchestration of the frozen numerical kernel on archived targets."""

from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import json
import multiprocessing
from pathlib import Path
import re
import sys
from time import perf_counter

import numpy as np

from nfl_value.coarse_control_study import kernel_hash, plain_reference, validate_point_fit
from nfl_value.component_allocation import integrate_allocated, pilot_allocation, weighted_total
from nfl_value.conditional_archive import SquareRootTarget
from nfl_value.conditional_cli import archive_inputs, environment, load as load_conditional
from nfl_value.density_cli import validate_pilot_manifest
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.mode_proposal import Work, WorkLimit
from nfl_value.multiseason_math import GROUPS
from nfl_value.powered_reference import EvidenceStore, compact, decision, read_manifest
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.reference_pilot import CASES, prepare_case
from nfl_value.replicated_reference import (
    conditional_integrand,
    diagnose_reference,
    summarize_integrals,
)
from nfl_value.study_blocks import read_case
from nfl_value.two_level_reference import combine, restore_proposal, sampling_hash
from nfl_value.variance_reference import BudgetExceeded

PLAN_HASH = "13b729efd65fa0cb70dc6b73f0983d656b95507c9ed402a877890ebc7b2f5232"
ADAPTER_FILES = (
    "scripts/archived_reference.py",
    "scripts/run_archived_reference.py",
    "scripts/analyze_archived_reference.py",
)
_STATE = None


def adapter_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in ADAPTER_FILES}))


def require_plan(plan):
    if sha256(json_bytes(plan)) != PLAN_HASH:
        raise ValueError("archived comparison differs from frozen design")
    result = []
    for name in ("candidate_plan", "archive_parent_plan"):
        value = json.loads(Path(plan[name]).read_text())
        if sha256(json_bytes(value)) != plan[name + "_sha256"]:
            raise ValueError("archived candidate or parent policy differs")
        result.append(value)
    if kernel_hash() != plan["known_kernel_sha256"]:
        raise ValueError("validated numerical package has changed")
    return tuple(result)


def authorize(plan, progress=lambda _: None):
    """Verify a pinned, previously validated study before any NFL input access."""
    require_plan(plan)
    receipt_bytes = Path(plan["known_receipt"]).read_bytes()
    if sha256(receipt_bytes) != plan["known_receipt_sha256"]:
        raise ValueError("known-answer reconstruction receipt differs")
    receipt = json.loads(receipt_bytes)
    store = EvidenceStore(plan["known_store"], compare=True)
    m = read_manifest(store, plan["known_report"])
    if (
        receipt["report_id"] != plan["known_report"]
        or json_bytes(receipt["manifest"]) != json_bytes(m)
        or m["code_revision"] != plan["known_producer"]
        or m["known_answer_validation_passed"] is not True
        or receipt["reconstruction"]["status"] != "passed"
        or receipt["reconstruction"]["exact_reconstruction"] is not True
        or receipt["reconstruction"]["analysis_bytes_identical"] is not True
        or receipt["reconstruction"]["post_replay_analysis_sha256"]
        != receipt["full_analysis"]["sha256"]
    ):
        raise ValueError("complete known-answer decision and exact proof required")
    records = {i: [] for i in m["plan"]["known_targets"]}
    inventory = {("manifests", plan["known_report"])}
    for entry in m["batches"]:
        case = read_case(store, entry["object"])
        i, b = entry["target"], entry["batch"]
        if case["target"] != i or case["arm"] != "candidate":
            raise ValueError("known case identity differs")
        for j, row in enumerate(case["records"]):
            if row["trial"] != j or row["entropy"] != [m["plan"]["base_seed"] + b, 0, i, j]:
                raise ValueError("known randomization domain differs")
        if len(case["records"]) != m["plan"]["trials_per_batch"]:
            raise ValueError("incomplete known-answer batch")
        records[i].extend(compact(r) for r in case["records"])
        inventory.add(("objects", entry["object"]))
        progress(f"verified known evidence {i}:{b}")
    decisions = {str(i): decision(rows, m["plan"]) for i, rows in records.items()}
    if json_bytes(decisions) != json_bytes(m["decisions"]) or not all(
        d["passed"] for d in decisions.values()
    ):
        raise ValueError("complete known-answer decisions do not reproduce")
    store.verify_inventory(inventory)
    verify_failed_predecessor(plan)
    verify_interrupted_predecessor(plan)
    return dict(
        known_report=plan["known_report"],
        known_source=plan["known_kernel_sha256"],
        receipt_sha256=plan["known_receipt_sha256"],
        verification="exact_pinned_inventory_hashes_and_recomputed_decisions",
        prior_full_semantic_analysis_sha256=receipt["full_analysis"]["sha256"],
        independent_trials_added=0,
        failed_predecessor=plan["predecessor"],
        interrupted_predecessor=plan["interrupted_predecessor"],
    )


def verify_interrupted_predecessor(plan):
    predecessor = plan["interrupted_predecessor"]
    body = Path(predecessor["receipt"]).read_bytes()
    if sha256(body) != predecessor["receipt_sha256"]:
        raise ValueError("interrupted predecessor receipt differs")
    receipt = json.loads(body)
    if (
        receipt["producer"] != predecessor["code_revision"]
        or receipt["adapter_sha256"] != predecessor["adapter_sha256"]
        or receipt["kernel_sha256"] != plan["known_kernel_sha256"]
        or sha256(json_bytes(receipt["plan"])) != predecessor["plan_sha256"]
        or receipt["plan_sha256"] != predecessor["plan_sha256"]
        or receipt["completed_case_records"] != 0
        or receipt["unreported_cases"] != plan["cases"]
        or receipt["partial_store_inventory"] != []
        or receipt["stdout_empty"] is not True
        or receipt["new_scientific_results_observed"] is not False
        or receipt["ranking_ready"] is not False
        or receipt["archived_agreement_passed"] is not False
        or receipt["calibration_completed"] is not False
    ):
        raise ValueError("interrupted predecessor cannot become completed evidence")


def verify_failed_predecessor(plan):
    """Bind the complete failed v1 and its already completed exact replay."""
    predecessor = plan["predecessor"]
    before = EvidenceStore(predecessor["store"], compare=True)
    pm = json.loads(before.read(predecessor["report_id"], manifest=True))
    receipt_bytes = Path(predecessor["receipt"]).read_bytes()
    if sha256(receipt_bytes) != predecessor["receipt_sha256"]:
        raise ValueError("failed predecessor replay receipt differs")
    replay = json.loads(receipt_bytes)
    if (
        pm["code_revision"] != predecessor["code_revision"]
        or pm["adapter_sha256"] != predecessor["adapter_sha256"]
        or pm["kernel_sha256"] != plan["known_kernel_sha256"]
        or pm["archived_agreement_passed"] is not False
        or pm["ranking_ready"] is not False
        or pm["calibration_completed"] is not False
        or set(pm["objects"]) != set(CASES)
        or json_bytes(replay["manifest"]) != json_bytes(pm)
        or replay["replay"]["exact_reconstruction"] is not True
        or replay["replay"]["report_id"] != predecessor["report_id"]
    ):
        raise ValueError("failed predecessor identity or exact replay differs")
    for name, digest in pm["objects"].items():
        record = json.loads(before.read(digest))
        if (
            json_bytes(record) != json_bytes(replay["cases"][name])
            or record["status"] != "failed"
            or record["numerical_valid"] is not False
            or record["error"] != "positive finite mass-pilot integral required"
        ):
            raise ValueError("complete predecessor failure evidence differs")
    before.verify_inventory(
        {("objects", digest) for digest in pm["objects"].values()}
        | {("manifests", predecessor["report_id"])}
    )


def load_archive(plan, progress=lambda _: None):
    """Only called after authorize; no live source fetch or primary refit."""
    _candidate, old = require_plan(plan)
    root = Path("data/derived")
    conditional, _ = load_conditional(
        SnapshotStore(root / "conditional-residual-controls"), old["conditional_controls"]
    )
    context, parent, density, _ = archive_inputs(conditional["plan"], progress)
    source = SnapshotStore(root / "density-reference")
    primary = json.loads(source.read(old["primary_pilot"], manifest=True))
    validate_pilot_manifest(primary)
    if (
        primary["parent_report"] != density["parent_report"]
        or json_bytes(primary["source_provenance"]) != json_bytes(parent["source_provenance"])
        or primary["evidence_cutoff"] != parent["evidence_cutoff"]
    ):
        raise ValueError("primary target, source archive or cutoff differs")
    for digest in primary["objects"].values():
        source.read(digest)
    repaired_store = SnapshotStore(root / "conditional-throughput-archive")
    cm = json.loads(repaired_store.read(old["conditional_archive"], manifest=True))
    repaired = json.loads(repaired_store.read(cm["objects"]["study"]))
    if (
        cm["control_report"] != old["conditional_controls"]
        or repaired["failed_fit_replay"]["status"] != "complete"
        or json_bytes(repaired["model_plan"]) != json_bytes(parent["plan"])
    ):
        raise ValueError("repaired initial geometry provenance differs")
    predictions = json.loads(source.read(primary["objects"]["predictions"]))
    return context, parent, density, primary, predictions, repaired


def anchors(context, prepared, name, matrices):
    if name == "real_team":
        counts = np.asarray(prepared.x.getnnz(axis=0)).ravel()
        indices = []
        for group in ("offense", "defense"):
            choices = [
                i for i, key in enumerate(prepared.names) if key.startswith(group + "/2026/")
            ]
            if not choices:
                raise ValueError("missing 2026 team anchor population")
            indices.append(min(choices, key=lambda i: (-int(counts[i]), prepared.names[i])))
        return dict(indices=indices, identities=[prepared.names[i] for i in indices])
    values = context["values"]
    weights = context["parent"]["season"]["benchmark_weights"]["first_unit"]
    choices = [i for i, v in enumerate(values) if weights.get(v["player_id"], 0) > 0]
    choices.sort(key=lambda i: (-values[i]["opportunities"], values[i]["player_id"]))
    if len(choices) < 2:
        raise ValueError("two first-unit anchors required independently of qualification")
    offset = list(matrices).index("first_unit") * len(values) if name == "real_evolving" else 0
    return dict(
        indices=[offset + i for i in choices[:2]],
        identities=[values[i]["player_id"] for i in choices[:2]],
    )


def execution_plan(candidate, plan, n, anchor_indices):
    if (
        type(n) is not int
        or n < 2
        or len(set(anchor_indices)) != 2
        or any(type(i) is not int or not 0 <= i < n for i in anchor_indices)
    ):
        raise ValueError("two distinct in-range endpoint anchors required")
    return dict(
        deepcopy(candidate),
        base_seed=plan["base_seed"],
        maximum_seconds_per_trial=plan["maximum_seconds_per_case"],
        maximum_target_evaluations=plan["maximum_target_evaluations"],
        endpoint_control={
            **candidate["endpoint_control"],
            "columns": [1 + n + i for i in anchor_indices]
            + [1 + 2 * n + i for i in anchor_indices],
        },
        allocation_ratio_columns=list(range(1, 1 + 3 * n)),
        allocation_tolerances=[plan["reference_mean_tolerance_sd"]] * n
        + [plan["reference_endpoint_cdf_tolerance"]] * (2 * n),
    )


def verify_components(record, sampling, p, width):
    e, entropy = record["components"], record["entropy"]
    masses = [v[0] for v in sampling.components("stabilized-mixture")]
    if (
        e["sampling_sha256"] != sampling_hash(sampling)
        or e["mixture_masses"] != masses
        or e["pilot_entropy"] != [*entropy, 30]
        or e["coarse_entropy"] != [*entropy, 0]
        or e["correction_entropy"] != [*entropy, 1]
        or e["adaptive"] is not True
    ):
        raise ValueError("archived component geometry or random domain differs")
    for k in ("pilot_plain", "pilot_controlled"):
        if np.asarray(e[k]).shape != (p["allocation_replicates"], len(masses), width):
            raise ValueError("archived pilot functional universe differs")
    allocation = pilot_allocation(e["pilot_plain"], e["pilot_controlled"], masses, p)
    if (
        json_bytes(allocation) != json_bytes(e["allocation"])
        or e["applied_counts"] != allocation["counts"]
    ):
        raise ValueError("archived allocation does not reproduce")
    for key, output in (
        ("coarse_components", "coarse"),
        ("plain_components", "plain_coarse"),
        ("correction_components", "correction"),
    ):
        raw = np.asarray(e[key], float)
        if raw.shape != (p["replicates"], len(masses), width) or json_bytes(
            weighted_total(raw, masses).tolist()
        ) != json_bytes(record[output]):
            raise ValueError("archived component means fail conservation")


def validate_record(record, initial, summaries, p, expected_identity):
    for k, v in expected_identity.items():
        if json_bytes(record[k]) != json_bytes(v):
            raise ValueError("archived case identity differs: " + k)
    if record["ranking_ready"] is not False or record["status"] not in ("complete", "failed"):
        raise ValueError("unexplained or admitted archived result")
    w = record["work"]
    if (
        any(type(n) is not int or n < 1 for n in w["counts"].values())
        or type(w["total"]) is not int
        or sum(w["counts"].values()) != w["total"]
        or not 0 <= w["total"] <= p["maximum_target_evaluations"]
    ):
        raise ValueError("invalid counted target work")
    if set(record["target_evaluations"]) != {"fine", "coarse"} or any(
        type(n) is not int or n < 0 for n in record["target_evaluations"].values()
    ):
        raise ValueError("invalid actual target evaluation counts")
    hits = record["log_target_cache_hits"]
    if set(hits) != {"fine", "coarse"} or any(type(n) is not int or n < 0 for n in hits.values()):
        raise ValueError("invalid observed log-target cache hits")
    accounted = sum(record["target_evaluations"].values()) + sum(hits.values())
    if accounted > w["total"] or (record["status"] == "complete" and accounted != w["total"]):
        raise ValueError("unaccounted actual target evaluations")
    if "density_scale" in record:
        scale = record["density_scale"]
        if (
            scale["source"] != "coarse_log_target_at_fixed_initial_mean"
            or scale["point"] != initial.mean.tolist()
            or not np.isfinite(scale["log_target"])
            or w["counts"].get("density_scale") != 1
        ):
            raise ValueError("density normalization is not the fixed counted scalar")
    elif record["status"] == "complete":
        raise ValueError("complete repaired case lacks density normalization")
    if record["status"] == "failed":
        if not record.get("error") or record["numerical_valid"] is not False:
            raise ValueError("failed archived case must remain explicit and invalid")
        return
    sampling = restore_protective_mixture(record["geometry"], initial, p)
    n, shifts = record["contrasts"], record["shifts"]
    if shifts != list(summaries):
        raise ValueError("prior settings lost their declared order")
    width = (1 + 3 * n) * len(shifts)
    validate_point_fit(
        record["fit"], sampling, [*record["entropy"], 2], p, width, p["endpoint_control"]
    )
    verify_components(record, sampling, p, width)
    total = combine(record["coarse"], record["correction"])
    reference = summarize_integrals(total, summaries, p, sampling, "stabilized-mixture")
    diagnosis = diagnose_reference(reference, contrasts=n, shifts=shifts, plan=p)
    plain = plain_reference(
        combine(record["plain_coarse"], record["correction"]), n, shifts, p, sampling
    )
    if any(
        json_bytes(record[k]) != json_bytes(v)
        for k, v in (("reference", reference), ("diagnosis", diagnosis), ("plain_reference", plain))
    ) or record["numerical_valid"] is not bool(reference["valid"] and record["primary_qmc_valid"]):
        raise ValueError("archived numerical decision does not reconstruct")


def prepare(plan, bundle, name):
    candidate, _old = require_plan(plan)
    context, parent, density, primary, predictions, repaired = bundle
    d, y, contrasts, variant, matrices = prepare_case(context, parent["plan"], name)
    response = sha256(y.astype("<f8").tobytes())
    if response != primary["cases"][name]["response_sha256"]:
        raise ValueError("archived response differs from frozen primary")
    shifts = [0.0, *parent["plan"]["qb_prior_mean_shifts"]] if name == "real_evolving" else [0.0]
    summaries = {
        s: {k: np.array(v) for k, v in predictions[name]["summaries"][str(s)].items()}
        for s in shifts
    }
    selected = anchors(context, d, name, matrices)
    labels = (
        d.names
        if name == "real_team"
        else [
            f"{benchmark}/{v['player_id']}"
            for benchmark in (matrices if name == "real_evolving" else ["first_unit"])
            for v in context["values"]
        ]
    )
    n = len(contrasts)
    if len(labels) != n or any(len(s["mean"]) != n for s in summaries.values()):
        raise ValueError("archived contrast labels or primary summaries differ")
    initial_geometry = (
        repaired["failed_fit_replay"]["geometries"]["stabilized-mixture"]
        if name == "continuous_prior_0"
        else density["cases"][name]["density"][0]["geometries"]["stabilized-mixture"]
    )
    initial = restore_proposal(initial_geometry, parent["plan"])
    p = execution_plan(candidate, plan, n, selected["indices"])
    identity = dict(
        name=name,
        contrasts=n,
        contrast_labels=labels,
        anchors=selected,
        shifts=shifts,
        response_sha256=response,
        initial_sampling_sha256=sampling_hash(initial),
        entropy=[plan["base_seed"], 0, plan["cases"].index(name), 0],
        primary_qmc_valid=primary["cases"][name]["qmc"]["valid"],
        execution_plan_sha256=sha256(json_bytes(p)),
    )
    return d, y, contrasts, variant, summaries, initial, p, identity


class TargetAccounting:
    """Observe existing exact-coordinate reuse without changing the target."""

    def __init__(self, target):
        self.target = target
        self.cache_hits = 0

    @property
    def evaluations(self):
        return self.target.evaluations

    def log_target(self, point):
        cached = tuple(point) in getattr(self.target, "cache", {})
        before = self.evaluations
        value = self.target.log_target(point)
        delta = self.evaluations - before
        if delta != (0 if cached else 1):
            raise ValueError("log-target cache and observed solve count disagree")
        self.cache_hits += int(cached)
        return value

    def conditional(self, point, contrasts):
        return self.target.conditional(point, contrasts)

    def prior(self, point, shift=0.0):
        return self.target.prior(point, shift)


def centered_density(target, initial, work):
    """Remove one fixed log-density constant; never alter relative probability."""
    work.charge("density_scale", 1)
    value = float(target.log_target(initial.mean))
    if not np.isfinite(value):
        raise ValueError("finite initial log-density scale required")

    def evaluate(points):
        return np.array([target.log_target(x) - value for x in np.atleast_2d(points)])

    return evaluate, dict(
        source="coarse_log_target_at_fixed_initial_mean",
        point=initial.mean.tolist(),
        log_target=value,
    )


def run_case(plan, bundle, name, progress=lambda _: None):
    start = perf_counter()
    d, y, contrasts, variant, summaries, initial, p, identity = prepare(plan, bundle, name)
    context, parent = bundle[:2]
    n, shifts = len(contrasts), identity["shifts"]
    record = dict(identity, status="failed", numerical_valid=False, ranking_ready=False)
    work, fine, coarse = Work(p), None, None
    try:
        groups = [g for g in GROUPS[variant] if g != "innovation"] + ["game"]
        args = (d, y, groups, context["parent"]["plan"], parent["plan"])
        limits = dict(
            evaluation_limit=p["maximum_target_evaluations"],
            deadline=start + plan["maximum_seconds_per_case"],
        )
        fine = TargetAccounting(SquareRootTarget(*args, **limits, original_residual=True))
        coarse = TargetAccounting(SquareRootTarget(*args, **limits, original_residual=False))

        progress(f"{name}: fitting the fixed proposal")
        log_density, record["density_scale"] = centered_density(coarse, initial, work)
        sampling = fit_protective_mixture(
            log_density, initial, entropy=identity["entropy"], plan=p, work=work
        )
        record["geometry"] = sampling.diagnostics
        work.charge("fine_offset", 1)
        offset = (
            fine.log_target(sampling.mean) - sampling.logpdf(sampling.mean, "stabilized-mixture")[0]
        )
        f = conditional_integrand(fine, contrasts, summaries, offset)
        g = conditional_integrand(coarse, contrasts, summaries, offset)

        def counted(function, group):
            def evaluate(points, logq):
                before = work.total // 25000
                work.charge(group, len(points))
                values = function(points, logq)
                if work.total // 25000 > before:
                    progress(f"{name}: completed batch at {work.total} reserved calls")
                return values

            return evaluate

        progress(f"{name}: integrating all declared functionals")
        out = integrate_allocated(
            counted(f, "fine_evaluation"),
            counted(g, "coarse_evaluation"),
            sampling,
            entropy=identity["entropy"],
            fitting_entropy=identity["entropy"],
            plan=p,
            adaptive=True,
            endpoint_settings=p["endpoint_control"],
        )
        record.update({k: out[k].tolist() for k in ("coarse", "correction", "plain_coarse")})
        record.update(fit=out["fit"], components=out["components"])
        reference = summarize_integrals(out["total"], summaries, p, sampling, "stabilized-mixture")
        record.update(
            status="complete",
            reference=reference,
            diagnosis=diagnose_reference(reference, contrasts=n, shifts=shifts, plan=p),
            plain_reference=plain_reference(
                combine(out["plain_coarse"], out["correction"]), n, shifts, p, sampling
            ),
            numerical_valid=bool(reference["valid"] and identity["primary_qmc_valid"]),
        )
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
        record.update(error=str(exc), budget_exhausted=isinstance(exc, (BudgetExceeded, WorkLimit)))
    record.update(
        work=work.record(),
        fit_trace=work.trace,
        target_evaluations={
            "fine": fine.evaluations if fine else 0,
            "coarse": coarse.evaluations if coarse else 0,
        },
        log_target_cache_hits={
            "fine": fine.cache_hits if fine else 0,
            "coarse": coarse.cache_hits if coarse else 0,
        },
    )
    seconds = perf_counter() - start
    validate_record(record, initial, summaries, p, identity)
    return record, seconds


def initialize(plan, source, adapter):
    global _STATE
    from nfl_value.powered_reference import forbid_network
    import socket

    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    if kernel_hash() != source or adapter_hash() != adapter:
        raise ValueError("archive producer source changed")
    # The parent verifies the full known study before launching workers.
    _STATE = (plan, source, adapter, load_archive(plan))


def worker(name):
    plan, source, adapter, bundle = _STATE
    result = run_case(plan, bundle, name, progress=lambda s: print(s, file=sys.stderr, flush=True))
    if kernel_hash() != source or adapter_hash() != adapter:
        raise ValueError("archive producer source changed during a case")
    return result


def build(output, plan, revision, *, workers=None, progress=lambda _: None):
    _candidate, old = require_plan(plan)
    if not isinstance(revision, str) or re.fullmatch("[0-9a-f]{40}", revision) is None:
        raise ValueError("full committed archive producer revision required")
    proof = authorize(plan, progress)
    source, adapter = kernel_hash(), adapter_hash()
    count = plan["workers"] if workers is None else workers
    if type(count) is not int or not 1 <= count <= plan["workers"]:
        raise ValueError("unreviewed archive worker count")
    # Load the provenance before spawning. Neither initialization nor workers
    # may access an NFL source before the complete pinned prerequisite passes.
    bundle = load_archive(plan, progress)
    _context, parent, _density, primary, _predictions, _repaired = bundle
    entries, decisions, timings = {}, {}, {}

    def retain(name, result):
        record, seconds = result
        entries[name] = output.put(json_bytes(record))
        decisions[name] = dict(status=record["status"], numerical_valid=record["numerical_valid"])
        timings[name] = seconds
        progress(
            f"{name}: {record['status']}; numerical_valid={record['numerical_valid']}; seconds={seconds:.1f}"
        )

    if count == 1:
        for name in plan["cases"]:
            retain(name, run_case(plan, bundle, name, progress=progress))
    else:
        with ProcessPoolExecutor(
            max_workers=count,
            mp_context=multiprocessing.get_context("spawn"),
            initializer=initialize,
            initargs=(plan, source, adapter),
        ) as pool:
            jobs = {pool.submit(worker, name): name for name in plan["cases"]}
            for future in as_completed(jobs):
                retain(jobs[future], future.result())
    if kernel_hash() != source or adapter_hash() != adapter:
        raise ValueError("archive producer changed during execution")
    if sum(timings.values()) > plan["maximum_aggregate_case_seconds"]:
        raise ValueError("aggregate archived case budget exceeded")
    manifest = dict(
        experiment=plan["experiment"],
        plan=plan,
        plan_sha256=sha256(json_bytes(plan)),
        code_revision=revision,
        kernel_sha256=source,
        adapter_sha256=adapter,
        environment=environment({"plan_version": 2}),
        proof=proof,
        objects={name: entries[name] for name in plan["cases"]},
        decisions={name: decisions[name] for name in plan["cases"]},
        primary_report=old["primary_pilot"],
        primary_objects=primary["objects"],
        model_plan=parent["plan"],
        source_provenance=parent["source_provenance"],
        evidence_cutoff=parent["evidence_cutoff"],
        season=primary["season"],
        archived_agreement_passed=all(d["numerical_valid"] for d in decisions.values()),
        nfl_data_used=True,
        calibration_completed=False,
        ranking_ready=False,
    )
    rid = output.put(json_bytes(manifest), manifest=True)
    output.verify_inventory(output.seen)
    return rid, manifest, timings


def read_result(output, rid):
    m = json.loads(output.read(rid, manifest=True))
    require_plan(m["plan"])
    if (
        m["plan_sha256"] != sha256(json_bytes(m["plan"]))
        or m["kernel_sha256"] != kernel_hash()
        or m["adapter_sha256"] != adapter_hash()
        or m["environment"] != environment({"plan_version": 2})
        or set(m["objects"]) != set(CASES)
        or set(m["decisions"]) != set(CASES)
        or m["ranking_ready"] is not False
        or m["calibration_completed"] is not False
        or m["nfl_data_used"] is not True
        or m["experiment"] != m["plan"]["experiment"]
        or re.fullmatch("[0-9a-f]{40}", m["code_revision"]) is None
    ):
        raise ValueError("archived manifest source, complete cases or admission differs")
    proof = authorize(m["plan"])
    bundle = load_archive(m["plan"])
    parent, primary = bundle[1], bundle[3]
    _candidate, old = require_plan(m["plan"])
    expected = dict(
        proof=proof,
        primary_report=old["primary_pilot"],
        primary_objects=primary["objects"],
        model_plan=parent["plan"],
        source_provenance=parent["source_provenance"],
        evidence_cutoff=parent["evidence_cutoff"],
        season=primary["season"],
    )
    for key, value in expected.items():
        if json_bytes(m[key]) != json_bytes(value):
            raise ValueError("archived evidence closure differs: " + key)
    for key in CASES:
        record = json.loads(output.read(m["objects"][key]))
        _d, _y, _l, _variant, summaries, initial, p, identity = prepare(m["plan"], bundle, key)
        validate_record(record, initial, summaries, p, identity)
        if record["name"] != key or m["decisions"][key] != {
            k: record[k] for k in ("status", "numerical_valid")
        }:
            raise ValueError("archived case decision differs from manifest")
    if m["archived_agreement_passed"] is not all(
        d["numerical_valid"] for d in m["decisions"].values()
    ):
        raise ValueError("incomplete archived study cannot pass")
    expected_objects = {("objects", digest) for digest in m["objects"].values()} | {
        ("manifests", rid)
    }
    output.verify_inventory(expected_objects)
    return m
