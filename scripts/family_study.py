"""Frozen offline layout comparison, complete failures and exact reconstruction."""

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
from scipy.stats import beta, binomtest

from nfl_value.coarse_control_study import kernel_hash, validate_point_fit
from nfl_value.component_allocation import component_integrals, pilot_allocation, weighted_total
from nfl_value.conditional_cli import environment
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.replicated_reference import confidence_sets, functional_check
from nfl_value.two_level_reference import combine, sampling_hash
from scripts.family_controls import anchors, fit_family, restore_family
from scripts.family_targets import fixture

PLAN_HASH = "db718113b8a9422de9007183682de1c11a3640143272810b73deae8b2f46e59e"
FILES = ("scripts/family_controls.py", "scripts/family_targets.py", "scripts/family_study.py")
_STATE = None


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def producer_revision():
    revision = committed_revision()
    dirty = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "--untracked-files=all",
            "--",
            *FILES,
            "config/family-control-preflight-v1.json",
            "config/repaired-work-preflight-v1.json",
        ],
        text=True,
    )
    if dirty.strip():
        raise ValueError("commit all numerical adapter and policy files before study execution")
    return revision


def require_plan(plan):
    if sha256(json_bytes(plan)) != PLAN_HASH:
        raise ValueError("family comparison differs from frozen design")
    parent = json.loads(Path(plan["parent_plan"]).read_bytes())
    if sha256(json_bytes(parent)) != plan["parent_plan_sha256"]:
        raise ValueError("frozen numerical parent differs")
    if kernel_hash() != plan["kernel_sha256"]:
        raise ValueError("historical numerical kernel differs")
    return parent


def execution_plan(parent, n):
    return {
        **parent,
        "allocation_ratio_columns": list(range(1, 1 + 3 * n)),
        "allocation_tolerances": [parent["reference_mean_tolerance_sd"]] * n
        + [parent["reference_endpoint_cdf_tolerance"]] * (2 * n),
        "endpoint_control": {**parent["endpoint_control"], "columns": anchors(n)},
    }


def expected_family(n, masses):
    width = 1 + 3 * n
    expected, den, tolerance, columns, upper = [], [], [], [], []
    for b, mass in enumerate(masses):
        offset = b * width
        expected.extend([mass, *([0.0] * n), *([0.025] * n), *([0.975] * n)])
        den.extend([-1, *([offset] * (3 * n))])
        columns.extend(range(offset + 1, offset + width))
        upper.extend(range(offset + 1 + 2 * n, offset + width))
        tolerance.extend([0.01] * n + [0.001] * (2 * n))
    return np.array(expected), den, np.array(tolerance), columns, upper


def assess(raw, n, masses):
    expected, den, tolerance, columns, upper = expected_family(n, masses)
    raw = np.asarray(raw, float)
    width = len(expected)
    if raw.ndim != 2 or raw.shape[1] != width + len(masses) * n:
        raise ValueError("complete full-family integrals and wrong endpoints required")
    bounds = confidence_sets(raw[:, :width], den)
    marginal = confidence_sets(raw[:, :width], den, simultaneous=False)
    wrong = raw[:, :width].copy()
    wrong[:, upper] = raw[:, width:]
    wrong_bounds = confidence_sets(wrong, den)
    select = lambda b: {k: b[k][columns] for k in ("estimate", "low", "high")}
    precise, discrepancy = functional_check(select(bounds), expected[columns], tolerance)
    wrong_passed, _ = functional_check(select(wrong_bounds), expected[columns], tolerance)
    covered = (bounds["low"] <= expected) & (expected <= bounds["high"])
    marginal_covered = (marginal["low"] <= expected) & (expected <= marginal["high"])
    return dict(
        precision_passed=precise,
        simultaneous_covered=bool(covered.all()),
        marginal_covered=marginal_covered.tolist(),
        covered=covered.tolist(),
        wrong_endpoints_rejected=not wrong_passed,
        bounds={k: v.tolist() for k, v in bounds.items() if k != "critical"},
        marginal_bounds={k: v.tolist() for k, v in marginal.items() if k != "critical"},
        simultaneous_critical=bounds["critical"],
        maximum_tolerance_ratio=float(np.max(discrepancy / tolerance)),
        scaled_errors=((bounds["estimate"][columns] - expected[columns]) / tolerance).tolist(),
        scaled_interval_halfwidth=(
            (bounds["high"][columns] - bounds["low"][columns]) / (2 * tolerance)
        ).tolist(),
    )


def plain_diagnostic(raw, n, masses):
    try:
        return dict(status="complete", **assess(raw, n, masses))
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
        return dict(status="failed", error=str(exc))


def integrate(fine, coarse, sampling, p, settings, n, blocks, arm, entropy, fitting):
    fitted = fit_family(
        coarse,
        sampling,
        entropy=[*fitting, 2],
        plan=p,
        settings=settings,
        contrasts=n,
        blocks=blocks,
        arm=arm,
    )
    parts = sampling.components("stabilized-mixture")
    masses = [part[0] for part in parts]
    pilot = component_integrals(
        coarse,
        sampling,
        entropy=[*fitting, 30],
        replicates=p["allocation_replicates"],
        counts=[p["allocation_component_nodes"]] * len(parts),
        fitted=fitted,
    )
    allocation = pilot_allocation(
        pilot["plain_components"], pilot["controlled_components"], masses, p
    )
    evaluated = component_integrals(
        coarse,
        sampling,
        entropy=[*entropy, 0],
        replicates=p["replicates"],
        counts=allocation["counts"],
        fitted=fitted,
    )

    def difference(x, q):
        return fine(x, q) - coarse(x, q)

    correction = component_integrals(
        difference,
        sampling,
        entropy=[*entropy, 1],
        replicates=p["replicates"],
        counts=[p["correction_nodes_per_replicate"] // len(parts)] * len(parts),
    )
    return dict(
        coarse=evaluated["controlled"].tolist(),
        plain_coarse=evaluated["plain"].tolist(),
        correction=correction["plain"].tolist(),
        fit=fitted.record(),
        components=dict(
            sampling_sha256=sampling_hash(sampling),
            mixture_masses=masses,
            pilot_entropy=[*fitting, 30],
            coarse_entropy=[*entropy, 0],
            correction_entropy=[*entropy, 1],
            pilot_plain=pilot["plain_components"].tolist(),
            pilot_controlled=pilot["controlled_components"].tolist(),
            allocation=allocation,
            coarse_components=evaluated["controlled_components"].tolist(),
            plain_components=evaluated["plain_components"].tolist(),
            correction_components=correction["plain_components"].tolist(),
        ),
    )


def trial(target, initial, truths, masses, function, plan, parent, target_id, trial_id, arm):
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(parent, n)
    entropy = [plan["base_seed"], plan["arms"].index(arm), target_id, trial_id]
    fitting = [plan["base_seed"], 2, target_id, trial_id]
    record = dict(status="failed", trial=trial_id, entropy=entropy, fitting_entropy=fitting)
    work = Work(p)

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
        record["geometry"] = sampling.diagnostics
        out = integrate(fine, coarse, sampling, p, plan, n, blocks, arm, entropy, fitting)
        record.update(out)
        record["assessment"] = assess(combine(out["coarse"], out["correction"]), n, masses)
        record["plain_assessment"] = plain_diagnostic(
            combine(out["plain_coarse"], out["correction"]), n, masses
        )
        record["status"] = "complete"
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
        record["error"] = str(exc)
    record.update(work=work.record(), fit_trace=work.trace)
    return record


def validate_record(record, initial, truths, masses, plan, parent, target, arm, trial_id):
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(parent, n)
    entropy = [plan["base_seed"], plan["arms"].index(arm), target, trial_id]
    fitting = [plan["base_seed"], 2, target, trial_id]
    if (
        record["trial"] != trial_id
        or record["entropy"] != entropy
        or record["fitting_entropy"] != fitting
        or record["status"] not in ("complete", "failed", "unattempted")
    ):
        raise ValueError("trial identity or randomization domain differs")
    if record["status"] == "unattempted":
        if record.get("error") != "aggregate time limit":
            raise ValueError("unexplained unattempted construction")
        return
    w = record["work"]
    if (
        any(type(x) is not int or x < 1 for x in w["counts"].values())
        or type(w["total"]) is not int
        or w["total"] != sum(w["counts"].values())
        or not 0 <= w["total"] <= p["maximum_target_evaluations"]
    ):
        raise ValueError("invalid complete work accounting")
    if record["status"] == "failed":
        if not record.get("error"):
            raise ValueError("failed construction lacks a reason")
        return
    sampling = restore_protective_mixture(record["geometry"], initial, p)
    width = blocks * (1 + 4 * n)
    if arm == "full_family":
        restore_family(
            record["fit"],
            sampling,
            entropy=[*fitting, 2],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            width=width,
        )
    else:
        validate_point_fit(record["fit"], sampling, [*fitting, 2], p, width, p["endpoint_control"])
    e = record["components"]
    proposal_masses = [part[0] for part in sampling.components("stabilized-mixture")]
    if (
        e["sampling_sha256"] != sampling_hash(sampling)
        or e["mixture_masses"] != proposal_masses
        or e["pilot_entropy"] != [*fitting, 30]
        or e["coarse_entropy"] != [*entropy, 0]
        or e["correction_entropy"] != [*entropy, 1]
    ):
        raise ValueError("component evidence identity differs")
    for key in ("pilot_plain", "pilot_controlled"):
        if np.asarray(e[key]).shape != (p["allocation_replicates"], len(proposal_masses), width):
            raise ValueError("pilot functional family differs")
    allocation = pilot_allocation(e["pilot_plain"], e["pilot_controlled"], proposal_masses, p)
    if json_bytes(allocation) != json_bytes(e["allocation"]):
        raise ValueError("independent allocation does not reconstruct")
    for key, output in (
        ("coarse_components", "coarse"),
        ("plain_components", "plain_coarse"),
        ("correction_components", "correction"),
    ):
        raw = np.asarray(e[key], float)
        if raw.shape != (p["replicates"], len(proposal_masses), width) or json_bytes(
            weighted_total(raw, proposal_masses).tolist()
        ) != json_bytes(record[output]):
            raise ValueError("component conservation or full family differs")
    for key, coarse_key in (("assessment", "coarse"), ("plain_assessment", "plain_coarse")):
        evaluator = assess if key == "assessment" else plain_diagnostic
        calculated = evaluator(combine(record[coarse_key], record["correction"]), n, masses)
        if json_bytes(record[key]) != json_bytes(calculated):
            raise ValueError("complete numerical assessment does not reconstruct")


def summarize(records, plan, width):
    n = plan["trials"]
    if len(records) != n or [r["trial"] for r in records] != list(range(n)):
        raise ValueError("complete ordered requested denominator required")
    complete = [r["assessment"] for r in records if r["status"] == "complete"]
    k = sum(r["simultaneous_covered"] for r in complete)
    marginal = (
        np.sum([r["marginal_covered"] for r in complete], axis=0)
        if complete
        else np.zeros(width, int)
    )
    if np.asarray(marginal).shape != (width,):
        raise ValueError("full coverage family differs")
    mp = [float(binomtest(int(x), n, 0.95, alternative="less").pvalue) for x in marginal]
    jp = float(binomtest(k, n, 0.95, alternative="less").pvalue)
    precise = sum(r["precision_passed"] for r in complete)
    rejects = sum(r["wrong_endpoints_rejected"] for r in complete)
    errors = np.asarray([r["scaled_errors"] for r in complete])
    mse = np.mean(errors**2, axis=0).tolist() if complete else None
    return dict(
        requested=n,
        complete=len(complete),
        failed=sum(r["status"] == "failed" for r in records),
        unattempted=sum(r["status"] == "unattempted" for r in records),
        precise=precise,
        precision_fraction=precise / n,
        joint_covered=k,
        joint_coverage=k / n,
        joint_coverage_interval95=[
            float(beta.ppf(0.025, k, n - k + 1)) if k else 0.0,
            float(beta.ppf(0.975, k + 1, n - k)) if k < n else 1.0,
        ],
        marginal_covered=marginal.tolist(),
        marginal_undercoverage_pvalues=mp,
        joint_undercoverage_pvalue=jp,
        wrong_endpoint_rejections=rejects,
        mse_per_coordinate=mse,
        mean_scaled_mse=float(np.mean(mse)) if mse is not None else None,
        mse_complete_only=len(complete) != n,
        screen_passed=bool(
            len(complete) == n
            and precise / n >= plan["minimum_precision_fraction"]
            and rejects == n
            and min(mp) >= plan["marginal_undercoverage_alpha"]
            and jp >= plan["joint_undercoverage_alpha"]
        ),
        numerical_certified=False,
        ranking_ready=False,
    )


def summary_row(record):
    """Raw arrays remain in immutable batches; keep aggregation memory bounded."""
    row = {k: record[k] for k in ("trial", "status", "assessment", "error", "work") if k in record}
    if record["status"] == "complete":
        row["matched_fit"] = dict(
            geometry_sha256=sha256(json_bytes(record["geometry"])),
            **{
                k: record["fit"][k]
                for k in ("training_entropy", "points_sha256", "responses_sha256", "weights_sha256")
            },
        )
    return row


def decide(summaries, plan):
    ratios, eligible = {}, True
    for target in (18, 19):
        baseline, candidate = [summaries[f"{a}/{target}"] for a in plan["arms"]]
        valid = baseline["complete"] == candidate["complete"] == plan["trials"]
        denominator = baseline["mean_scaled_mse"]
        ratio = candidate["mean_scaled_mse"] / denominator if valid and denominator > 0 else None
        ratios[str(target)] = ratio
        eligible &= valid and ratio is not None
    if eligible:
        combined = sum(summaries[f"full_family/{i}"]["mean_scaled_mse"] for i in (18, 19)) / sum(
            summaries[f"anchors/{i}"]["mean_scaled_mse"] for i in (18, 19)
        )
    else:
        combined = None
    screen = all(summaries[f"full_family/{i}"]["screen_passed"] for i in plan["targets"])
    efficiency = bool(
        eligible
        and combined <= plan["maximum_combined_mse_ratio"]
        and max(ratios.values()) <= plan["maximum_single_mse_ratio"]
    )
    return dict(
        candidate_screen_passed=screen,
        efficiency_passed=efficiency,
        per_target_mse_ratio=ratios,
        combined_mse_ratio=combined,
        progress_to_further_validation=screen and efficiency,
        numerical_certified=False,
        ranking_ready=False,
        nfl_data_used=False,
    )


def initialize(plan, source):
    global _STATE
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    parent = require_plan(plan)
    if source_hash() != source:
        raise ValueError("family producer differs at worker start")
    _STATE = (plan, parent, {i: fixture(i, plan, parent) for i in plan["targets"]})


def worker(job):
    target_id, batch, arm, deadline = job
    plan, parent, fixtures = _STATE
    target, initial, truths, masses, function = fixtures[target_id]
    records, start = [], perf_counter()
    for j in range(batch * 8, (batch + 1) * 8):
        if perf_counter() >= deadline:
            r = dict(
                status="unattempted",
                trial=j,
                error="aggregate time limit",
                entropy=[plan["base_seed"], plan["arms"].index(arm), target_id, j],
                fitting_entropy=[plan["base_seed"], 2, target_id, j],
            )
        else:
            r = trial(target, initial, truths, masses, function, plan, parent, target_id, j, arm)
        validate_record(r, initial, truths, masses, plan, parent, target_id, arm, j)
        records.append(r)
    return dict(
        target=target_id, batch=batch, arm=arm, truths=truths, masses=masses, records=records
    ), perf_counter() - start


def build(output, plan, revision, *, progress=lambda _: None):
    require_plan(plan)
    source = source_hash()
    start, saved, timings = perf_counter(), {}, {}
    deadline = start + plan["maximum_seconds_total"]
    jobs = [
        (i, b, a, deadline)
        for i in plan["targets"]
        for b in range(plan["trials"] // 8)
        for a in plan["arms"]
    ]
    records = {f"{a}/{i}": [] for a in plan["arms"] for i in plan["targets"]}
    with ProcessPoolExecutor(
        max_workers=plan["workers"],
        mp_context=multiprocessing.get_context("spawn"),
        initializer=initialize,
        initargs=(plan, source),
    ) as pool:
        pending = {pool.submit(worker, job): job[:3] for job in jobs}
        for future in as_completed(pending):
            result, seconds = future.result()
            del pending[future]
            key = f"{result['arm']}/{result['target']}/{result['batch']}"
            saved[key] = output.put(json_bytes(result))
            records[f"{result['arm']}/{result['target']}"].extend(
                summary_row(r) for r in result["records"]
            )
            timings[key] = seconds
            complete = sum(r["status"] == "complete" for r in result["records"])
            progress(f"{len(saved)}/{len(jobs)} batches: {key}, {complete}/8 complete")
    summaries = {
        k: summarize(
            sorted(rows, key=lambda r: r["trial"]), plan, 7 if int(k.split("/")[1]) < 18 else 75
        )
        for k, rows in records.items()
    }
    manifest = dict(
        experiment=plan["experiment"],
        plan=plan,
        plan_sha256=PLAN_HASH,
        code_revision=revision,
        kernel_sha256=kernel_hash(),
        source_sha256=source,
        environment=environment({"plan_version": 2}),
        objects=saved,
        summaries=summaries,
        decision=decide(summaries, plan),
        ranking_ready=False,
        numerical_certified=False,
    )
    digest = output.put(json_bytes(manifest), manifest=True)
    output.verify_inventory({("objects", d) for d in saved.values()} | {("manifests", digest)})
    return digest, manifest, dict(batches=timings, wall_seconds=perf_counter() - start)


def read_result(output, digest, progress=lambda _: None):
    m = json.loads(output.read(digest, manifest=True))
    plan = m["plan"]
    parent = require_plan(plan)
    if (
        m["source_sha256"] != source_hash()
        or m["kernel_sha256"] != kernel_hash()
        or m["plan_sha256"] != PLAN_HASH
        or m["environment"] != environment({"plan_version": 2})
        or m["ranking_ready"] is not False
        or m["numerical_certified"] is not False
    ):
        raise ValueError("saved family study identity differs")
    wanted = {
        f"{a}/{i}/{b}"
        for a in plan["arms"]
        for i in plan["targets"]
        for b in range(plan["trials"] // 8)
    }
    if set(m["objects"]) != wanted:
        raise ValueError("complete frozen batch universe required")
    records = {}
    for target_id in plan["targets"]:
        _target, initial, truths, masses, _function = fixture(target_id, plan, parent)
        for arm in plan["arms"]:
            rows = []
            for batch in range(plan["trials"] // 8):
                key = f"{arm}/{target_id}/{batch}"
                obj = json.loads(output.read(m["objects"][key]))
                if (
                    obj["target"] != target_id
                    or obj["batch"] != batch
                    or obj["arm"] != arm
                    or obj["truths"] != truths
                    or obj["masses"] != masses
                    or len(obj["records"]) != 8
                ):
                    raise ValueError("batch truth, identity or denominator differs")
                for j, record in enumerate(obj["records"]):
                    validate_record(
                        record, initial, truths, masses, plan, parent, target_id, arm, batch * 8 + j
                    )
                rows.extend(summary_row(r) for r in obj["records"])
                progress(f"verified {key}")
            records[f"{arm}/{target_id}"] = rows
        for a, b in zip(records[f"anchors/{target_id}"], records[f"full_family/{target_id}"]):
            if a["status"] == b["status"] == "complete":
                if a["matched_fit"] != b["matched_fit"]:
                    raise ValueError("matched fitting geometry or responses differ")
    summaries = {
        k: summarize(v, plan, 7 if int(k.split("/")[1]) < 18 else 75) for k, v in records.items()
    }
    if json_bytes(m["summaries"]) != json_bytes(summaries) or m["decision"] != decide(
        summaries, plan
    ):
        raise ValueError("full study decision does not reconstruct")
    output.verify_inventory(
        {("objects", d) for d in m["objects"].values()} | {("manifests", digest)}
    )
    return m, records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument(
        "--plan", type=Path, default=Path("config/family-control-preflight-v1.json")
    )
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
                raise ValueError("new empty study store required; preserve prior attempts")
            plan, revision = json.loads(args.plan.read_bytes()), producer_revision()
        else:
            m, _records = read_result(output, args.report_id, progress)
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
            raise ValueError("complete family study does not reproduce exactly")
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
        print(f"Full-family study failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
