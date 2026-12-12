"""Frozen transport feasibility with complete accounting and offline reconstruction."""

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

from nfl_value.component_allocation import component_integrals, pilot_allocation
from nfl_value.conditional_cli import environment
from nfl_value.control_variates import METHOD, training_points
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.two_level_reference import sampling_hash
from scripts import kernel_study as parent_study, triangular_transport as transport
from scripts.amortized_controls import ratio_transform, variance_terms
from scripts.amortized_study import aggregate, execution_plan, identity
from scripts.family_controls import fit_family, restore_family
from scripts import inner_residual_study as previous

CONFIG = "config/transport-feasibility-v1.json"
PLAN_HASH = "627849e2d8f63ff6473c36ba28b6eb396c0dd917d06de14d27b8bacd9b433a12"
FILES = ("scripts/triangular_transport.py", "scripts/transport_study.py")
STAGES = (
    "physical_geometry",
    "map_fit",
    "baseline_fit",
    "candidate_fit",
    "baseline_diagnostic",
    "candidate_diagnostic",
)


class ProposalWork(Work):
    """A fit's receipt starts at zero; every call also charges the full experiment."""

    def __init__(self, parent):
        super().__init__(parent.plan, parent.clock)
        self.parent = parent

    def charge(self, group, n):
        self.parent.charge(group, n)
        super().charge(group, n)


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def require_plan(plan):
    parent = json.loads(Path(plan["parent_plan"]).read_bytes())
    if (
        sha256(json_bytes(plan)) != PLAN_HASH
        or sha256(json_bytes(parent)) != plan["parent_sha256"]
        or parent_study.source_hash() != plan["parent_source_sha256"]
    ):
        raise ValueError("frozen transport plan or source dependency differs")
    parent_study.require_plan(parent)
    return parent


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
            "docs/TRANSPORT_DESIGN.md",
        ],
        text=True,
    ).strip():
        raise ValueError("commit transport design and producer before outcomes")
    parent_study.producer_revision()
    return committed_revision()


def fixtures(plan):
    return parent_study.fixtures(require_plan(plan))


def fit_arm(
    function, sampling, entropy, control_domain, allocation_domain, plan, settings, n, blocks
):
    fitted = fit_family(
        function,
        sampling,
        entropy=[*entropy, control_domain],
        plan=plan,
        settings=settings,
        contrasts=n,
        blocks=blocks,
        arm="full_family",
    )
    parts = sampling.components(METHOD)
    pilot = component_integrals(
        function,
        sampling,
        entropy=[*entropy, allocation_domain],
        replicates=plan["allocation_replicates"],
        counts=[plan["allocation_component_nodes"]] * len(parts),
        fitted=fitted,
    )
    masses = [part[0] for part in parts]
    allocation = pilot_allocation(
        pilot["plain_components"], pilot["controlled_components"], masses, plan
    )
    return fitted, dict(
        geometry=sampling.diagnostics,
        sampling_sha256=sampling_hash(sampling),
        fit=fitted.record(),
        mixture_masses=masses,
        allocation=allocation,
        pilot_plain=pilot["plain_components"].tolist(),
        pilot_controlled=pilot["controlled_components"].tolist(),
    )


def diagnostic(function, sampling, fitted, entropy, nodes, transform):
    parts = sampling.components(METHOD)
    points, _ = training_points(sampling, entropy, nodes * len(parts))
    logq = sampling.logpdf(points, METHOD)
    raw, adjustment = function(points, logq), fitted.adjustment(points, logq)
    terms = [
        variance_terms(
            raw[j * nodes : (j + 1) * nodes] @ transform,
            adjustment[j * nodes : (j + 1) * nodes] @ transform,
        )
        for j in range(len(parts))
    ]
    return dict(
        terms=terms,
        entropy=entropy,
        points_sha256=transport.array_hash(points),
        logq_sha256=transport.array_hash(logq),
        responses_sha256=transport.array_hash(raw),
    )


def trial(fixture, plan, parent, target_id, trial_id):
    target, initial, truths, _, function = fixture
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(plan, parent, n)
    row = dict(status="failed", **identity(plan, target_id, trial_id), arms={}, work_stages={})
    entropy = row["fitting_entropy"]
    work, started, stage = Work(p), perf_counter(), STAGES[0]
    previous_work, timings, previous_time = 0, {}, started

    def finish():
        nonlocal previous_work, previous_time
        now = perf_counter()
        row["work_stages"][stage] = work.total - previous_work
        timings[stage] = now - previous_time
        previous_work, previous_time = work.total, now

    def coarse(points, logq):
        work.charge("coarse_evaluation", len(points))
        return (
            np.asarray(function(points, logq))
            * (1 + p["known_surrogate_amplitude"] * np.sin(np.asarray(points).sum(axis=1)))[:, None]
        )

    def density(points):
        points = np.atleast_2d(points)
        return target.logpdf(points) + np.log1p(
            p["known_surrogate_amplitude"] * np.sin(points.sum(axis=1))
        )

    try:
        physical = fit_protective_mixture(
            density, initial, entropy=[*entropy, 80], plan=p, work=ProposalWork(work)
        )
        row["physical_geometry"] = physical.diagnostics
        finish()
        stage = STAGES[1]
        x, weights = training_points(physical, [*entropy, 81], plan["map_training_nodes"])
        q = physical.logpdf(x, METHOD)
        raw = coarse(x, q)
        if not np.isfinite(raw).all() or np.any(raw[:, 0] < 0):
            raise ValueError("invalid primary density mass")
        with np.errstate(divide="ignore"):
            logw = np.log(weights) + np.log(raw[:, 0])
        mapping, record = transport.fit(
            x, logw, order=plan["order"], ridge=plan["relative_ridge"], entropy=[*entropy, 81]
        )
        roundtrip = mapping.forward(mapping.inverse(x))
        if not np.allclose(roundtrip, x, rtol=1e-10, atol=1e-10):
            raise ValueError("fitted map round trip failed")
        row.update(
            map=record,
            map_log_weights=[None if np.isneginf(v) else float(v) for v in logw],
            training_reference=(weights @ raw).tolist(),
            training_logq_sha256=transport.array_hash(q),
            round_trip_maximum_absolute_error=float(np.max(np.abs(roundtrip - x))),
            log_jacobian=mapping.log_jacobian,
        )
        transform = ratio_transform(row["training_reference"], n, blocks)
        finish()
        stage = STAGES[2]
        baseline, row["arms"]["baseline"] = fit_arm(
            coarse, physical, entropy, 82, 83, p, plan, n, blocks
        )
        finish()
        stage = STAGES[3]
        latent_function = transport.pullback_integrand(coarse, mapping)
        latent = fit_protective_mixture(
            transport.pullback_density(density, mapping),
            initial,
            entropy=[*entropy, 84],
            plan=p,
            work=ProposalWork(work),
        )
        candidate, row["arms"]["candidate"] = fit_arm(
            latent_function, latent, entropy, 85, 86, p, plan, n, blocks
        )
        finish()
        row["prospective_standalone_target_calls"] = sum(
            row["work_stages"][s] for s in (STAGES[0], STAGES[1], STAGES[3])
        ) + p["replicates"] * (p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"])
        for arm, sampling, fitted, f, domain in (
            ("baseline", physical, baseline, coarse, 87),
            ("candidate", latent, candidate, latent_function, 88),
        ):
            stage = arm + "_diagnostic"
            row["arms"][arm]["diagnostic"] = diagnostic(
                f,
                sampling,
                fitted,
                [*entropy, domain],
                plan["diagnostic_nodes_per_component"],
                transform,
            )
            finish()
        if perf_counter() - started > plan["maximum_seconds_per_trial"]:
            raise ValueError("per-trial time limit")
        row["status"] = "complete"
    except (ValueError, np.linalg.LinAlgError, FloatingPointError) as error:
        row.update(error=str(error), failed_stage=stage)
    row["work"] = work.record()
    return row, dict(total_seconds=perf_counter() - started, stages=timings)


def energy(arm):
    return aggregate(
        dict(
            mixture_masses=arm["mixture_masses"],
            allocation=arm["allocation"],
            diagnostic_terms=arm["diagnostic"]["terms"],
        ),
        "diagnostic_terms",
    )


def summarize(records, plan):
    if set(records) != {str(i) for i in plan["targets"]}:
        raise ValueError("missing target denominator")
    summaries = {}
    for target, rows in records.items():
        if (
            len(rows) != plan["trials"]
            or {r["trial"] for r in rows} != set(range(plan["trials"]))
            or any(r["target"] != int(target) for r in rows)
        ):
            raise ValueError("incomplete or duplicate trial denominator")
        counts = {
            status: sum(r["status"] == status for r in rows)
            for status in ("complete", "failed", "unattempted")
        }
        result = dict(requested=len(rows), **counts, feasibility_passed=False)
        if counts["complete"] == len(rows):
            totals = {
                arm: {
                    term: np.sum([energy(r["arms"][arm])[term] for r in rows], axis=0)
                    for term in ("baseline", "adjustment", "minus_twice_covariance", "residual")
                }
                for arm in ("baseline", "candidate")
            }
            b, c = totals["baseline"]["residual"], totals["candidate"]["residual"]
            zeros = bool(np.any((b == 0) & (c > 0)))
            ratios = np.divide(c, b, out=np.zeros_like(c), where=b > 0)
            total_ratio = float(c.sum() / b.sum()) if b.sum() > 0 else None
            limit = (
                plan["maximum_curved_energy_ratio"]
                if int(target) in (20, 26)
                else plan["maximum_mixture_energy_ratio"]
            )
            maximum_work = max(r["prospective_standalone_target_calls"] for r in rows)
            result.update(
                total_energy_ratio=total_ratio,
                maximum_coordinate_variance_ratio=float(ratios.max()),
                coordinate_variance_ratios=ratios.tolist(),
                zero_baseline_failure=zeros,
                maximum_prospective_work=maximum_work,
                signed_arm_totals={
                    a: {k: v.tolist() for k, v in ts.items()} for a, ts in totals.items()
                },
                feasibility_passed=bool(
                    total_ratio is not None
                    and total_ratio <= limit
                    and not zeros
                    and ratios.max() <= plan["maximum_coordinate_variance_ratio"]
                    and maximum_work <= plan["maximum_prospective_standalone_target_evaluations"]
                ),
            )
        summaries[target] = result
    return summaries


def validate(row, fixture, plan, parent, i, j):
    if any(row.get(k) != v for k, v in identity(plan, i, j).items()) or row.get("status") not in (
        "complete",
        "failed",
        "unattempted",
    ):
        raise ValueError("invalid trial identity or status")
    if row["status"] == "unattempted":
        if set(row) != set(identity(plan, i, j)) | {"status", "error"} or row["error"] not in (
            "storage limit",
            "aggregate time limit",
        ):
            raise ValueError("unattempted record hides work")
        return
    work = row["work"]
    if (
        any(type(v) is not int or v < 1 for v in work["counts"].values())
        or work["total"] != sum(work["counts"].values())
        or work["total"] > plan["maximum_diagnostic_target_evaluations"]
    ):
        raise ValueError("invalid target work accounting")
    if row["status"] == "failed":
        if not row.get("error") or row.get("failed_stage") not in STAGES:
            raise ValueError("missing retained failure")
        return
    _, initial, truths, _, _ = fixture
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(plan, parent, n)
    entropy = row["fitting_entropy"]
    physical = restore_protective_mixture(row["physical_geometry"], initial, p)
    if row["physical_geometry"]["entropy"] != [*entropy, 80]:
        raise ValueError("physical proposal fitting domain differs")
    x, _ = training_points(physical, [*entropy, 81], plan["map_training_nodes"])
    logw = np.array([-np.inf if v is None else v for v in row["map_log_weights"]])
    mapping, fitted = transport.fit(
        x, logw, order=plan["order"], ridge=plan["relative_ridge"], entropy=[*entropy, 81]
    )
    if (
        json_bytes(fitted) != json_bytes(row["map"])
        or row["log_jacobian"] != mapping.log_jacobian
        or row["training_logq_sha256"] != transport.array_hash(physical.logpdf(x, METHOD))
    ):
        raise ValueError("saved map, weights or density differs")
    err = float(np.max(np.abs(mapping.forward(mapping.inverse(x)) - x)))
    if err != row["round_trip_maximum_absolute_error"] or not np.allclose(
        mapping.forward(mapping.inverse(x)), x, rtol=1e-10, atol=1e-10
    ):
        raise ValueError("map reconstruction differs")
    ratio_transform(row["training_reference"], n, blocks)
    if set(row["arms"]) != {"baseline", "candidate"}:
        raise ValueError("both comparator arms required")
    for name, geometry_domain, control_domain, diagnostic_domain in (
        ("baseline", 80, 82, 87),
        ("candidate", 84, 85, 88),
    ):
        arm = row["arms"][name]
        sampling = restore_protective_mixture(arm["geometry"], initial, p)
        if (
            arm["geometry"]["entropy"] != [*entropy, geometry_domain]
            or arm["sampling_sha256"] != sampling_hash(sampling)
            or arm["mixture_masses"] != [v[0] for v in sampling.components(METHOD)]
        ):
            raise ValueError("arm proposal or masses differ")
        if name == "baseline" and json_bytes(arm["geometry"]) != json_bytes(
            row["physical_geometry"]
        ):
            raise ValueError("baseline geometry differs from fitting proposal")
        restore_family(
            arm["fit"],
            sampling,
            entropy=[*entropy, control_domain],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            width=blocks * (1 + 4 * n),
        )
        allocated = pilot_allocation(
            np.asarray(arm["pilot_plain"]),
            np.asarray(arm["pilot_controlled"]),
            arm["mixture_masses"],
            p,
        )
        if allocated != arm["allocation"]:
            raise ValueError("arm allocation differs")
        nodes = plan["diagnostic_nodes_per_component"]
        dx, _ = training_points(
            sampling, [*entropy, diagnostic_domain], nodes * len(sampling.components(METHOD))
        )
        d = arm["diagnostic"]
        if (
            d["entropy"] != [*entropy, diagnostic_domain]
            or d["points_sha256"] != transport.array_hash(dx)
            or d["logq_sha256"] != transport.array_hash(sampling.logpdf(dx, METHOD))
            or energy(arm)["residual"].shape != (blocks * (1 + 4 * n),)
        ):
            raise ValueError("complete independent diagnostic differs")
    stages = row["work_stages"]
    if (
        set(stages) != set(STAGES)
        or any(type(v) is not int or v < 1 for v in stages.values())
        or sum(stages.values()) != work["total"]
        or stages["map_fit"] != plan["map_training_nodes"]
    ):
        raise ValueError("stage work accounting differs")
    for arm in ("baseline", "candidate"):
        if stages[arm + "_diagnostic"] != plan["diagnostic_nodes_per_component"] * len(
            row["arms"][arm]["mixture_masses"]
        ):
            raise ValueError("diagnostic work differs")
    prospective = sum(stages[s] for s in (STAGES[0], STAGES[1], STAGES[3])) + p["replicates"] * (
        p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"]
    )
    if prospective != row["prospective_standalone_target_calls"]:
        raise ValueError("candidate standalone work omits fitting or includes comparator work")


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
        m["experiment"] != plan["experiment"]
        or m["plan_sha256"] != PLAN_HASH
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
