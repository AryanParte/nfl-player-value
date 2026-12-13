"""Frozen protected transport comparison with actual fitting reuse and exact replay."""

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
from nfl_value.control_variates import METHOD
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import fit_protective_mixture, restore_protective_mixture
from nfl_value.two_level_reference import sampling_hash
from scripts import protected_transport as combined, triangular_transport as transport
from scripts import transport_study as parent_study, inner_residual_study as previous
from scripts.amortized_controls import ratio_transform, variance_terms
from scripts.amortized_study import execution_plan, identity
from scripts.family_controls import restore_family
from scripts.transport_study import ProposalWork, summarize

CONFIG = "config/protected-transport-v1.json"
PLAN_HASH = "a0ac0d6260d4202826b6c2253920d608a01960580319214261f85f7bbe7a2a59"
FILES = ("scripts/protected_transport.py", "scripts/protected_transport_study.py")
STAGES = (
    "physical_geometry",
    "map_reuse",
    "physical_fit",
    "baseline_allocation",
    "latent_fit",
    "joint_fit",
    "candidate_allocation",
    "baseline_diagnostic",
    "candidate_diagnostic",
)


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def require_plan(plan):
    parent = json.loads(Path(plan["parent_plan"]).read_bytes())
    if (
        sha256(json_bytes(plan)) != PLAN_HASH
        or sha256(json_bytes(parent)) != plan["parent_sha256"]
        or parent_study.source_hash() != plan["parent_source_sha256"]
    ):
        raise ValueError("frozen protected-transport plan or source dependency differs")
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
            "docs/PROTECTED_TRANSPORT_DESIGN.md",
        ],
        text=True,
    ).strip():
        raise ValueError("commit design and producer before development outcomes")
    parent_study.producer_revision()
    return committed_revision()


def fixtures(plan):
    return parent_study.fixtures(require_plan(plan))


def combined_diagnostic(function, sampling, fitted, entropy, nodes, transform):
    x = sampling.points(entropy, [nodes] * len(sampling.parts))
    q = sampling.logpdf(x)
    y, a = function(x, q), fitted.adjustment(x, q)
    return dict(
        terms=[
            variance_terms(
                y[j * nodes : (j + 1) * nodes] @ transform,
                a[j * nodes : (j + 1) * nodes] @ transform,
            )
            for j in range(len(sampling.parts))
        ],
        entropy=entropy,
        points_sha256=transport.array_hash(x),
        logq_sha256=transport.array_hash(q),
        responses_sha256=transport.array_hash(y),
    )


def allocation_record(pilot, masses, p):
    return dict(
        mixture_masses=masses,
        allocation=pilot_allocation(
            pilot["plain_components"], pilot["controlled_components"], masses, p
        ),
        pilot_plain=pilot["plain_components"].tolist(),
        pilot_controlled=pilot["controlled_components"].tolist(),
    )


def standalone_calls(stages, plan):
    return sum(
        stages[s]
        for s in (
            "physical_geometry",
            "physical_fit",
            "latent_fit",
            "map_reuse",
            "joint_fit",
            "candidate_allocation",
        )
    ) + (
        plan["replicates"]
        * (plan["nodes_per_replicate"] + 2 * plan["correction_nodes_per_replicate"])
    )


def trial(fixture, plan, parent, target_id, trial_id):
    target, initial, truths, _, function = fixture
    n, blocks = len(truths[0]["mean"]), len(truths)
    p = execution_plan(plan, parent, n)
    row = dict(status="failed", **identity(plan, target_id, trial_id), arms={}, work_stages={})
    entropy = row["fitting_entropy"]
    work, started, stage = Work(p), perf_counter(), STAGES[0]
    previous_work, previous_time, timings = 0, started, {}

    def finish():
        nonlocal previous_work, previous_time
        now = perf_counter()
        row["work_stages"][stage] = work.total - previous_work
        timings[stage] = now - previous_time
        previous_work, previous_time = work.total, now

    def coarse(x, q):
        work.charge("coarse_evaluation", len(x))
        return (
            np.asarray(function(x, q))
            * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
        )

    def density(x):
        return target.logpdf(x) + np.log1p(p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))

    try:
        physical = fit_protective_mixture(
            density, initial, entropy=[*entropy, 90], plan=p, work=ProposalWork(work)
        )
        row["physical_geometry"] = physical.diagnostics
        finish()
        stage = "map_reuse"
        x, logw, reuse = combined.reused_map_samples(physical, initial, p)
        mapping, map_record = transport.fit(
            x, logw, order=plan["order"], ridge=plan["relative_ridge"], entropy=[*entropy, 91]
        )
        roundtrip = mapping.forward(mapping.inverse(x))
        if not np.allclose(roundtrip, x, rtol=1e-10, atol=1e-10):
            raise ValueError("map round trip failed")
        row.update(
            map=map_record,
            map_reuse=reuse,
            log_jacobian=mapping.log_jacobian,
            round_trip_maximum_absolute_error=float(np.max(np.abs(roundtrip - x))),
        )
        finish()
        stage = "physical_fit"
        baseline, pcache = combined.fit_cached(coarse, physical, [*entropy, 92], p, plan, n, blocks)
        _, w, _, y = combined.cached_batch(pcache, baseline, physical, p)
        row.update(physical_cache=pcache, training_reference=(w @ y).tolist())
        transform = ratio_transform(row["training_reference"], n, blocks)
        finish()
        stage = "baseline_allocation"
        masses = [v[0] for v in physical.components(METHOD)]
        pilot = component_integrals(
            coarse,
            physical,
            entropy=[*entropy, 93],
            replicates=p["allocation_replicates"],
            counts=[p["allocation_component_nodes"]] * len(masses),
            fitted=baseline,
        )
        row["arms"]["baseline"] = dict(
            fit=baseline.record(),
            geometry=physical.diagnostics,
            sampling_sha256=sampling_hash(physical),
            allocation_entropy=[*entropy, 93],
            **allocation_record(pilot, masses, p),
        )
        finish()
        stage = "latent_fit"
        latent = combined.latent_proposal(
            len(initial.mean), plan["latent_central_mass"], plan["latent_df"]
        )
        latent_fit, lcache = combined.fit_cached(
            transport.pullback_integrand(coarse, mapping),
            latent,
            [*entropy, 94],
            p,
            plan,
            n,
            blocks,
        )
        row.update(latent_fit=latent_fit.record(), latent_cache=lcache)
        finish()
        stage = "joint_fit"
        mixture = combined.ProtectedTransport(physical, latent, mapping, plan["physical_mass"])
        candidate = combined.fit_joint(
            mixture, baseline, latent_fit, pcache, lcache, p, [*entropy, 95]
        )
        finish()
        stage = "candidate_allocation"
        pilot = combined.component_integrals(
            coarse,
            mixture,
            candidate,
            entropy=[*entropy, 96],
            replicates=p["allocation_replicates"],
            counts=[p["allocation_component_nodes"]] * len(mixture.parts),
        )
        row["arms"]["candidate"] = dict(
            fit=candidate.record(),
            geometry=mixture.state(),
            sampling_sha256=sha256(json_bytes(mixture.state())),
            allocation_entropy=[*entropy, 96],
            **allocation_record(pilot, mixture.masses, p),
        )
        finish()
        row["prospective_standalone_target_calls"] = standalone_calls(row["work_stages"], p)
        stage = "baseline_diagnostic"
        row["arms"]["baseline"]["diagnostic"] = parent_study.diagnostic(
            coarse,
            physical,
            baseline,
            [*entropy, 97],
            plan["diagnostic_nodes_per_component"],
            transform,
        )
        finish()
        stage = "candidate_diagnostic"
        row["arms"]["candidate"]["diagnostic"] = combined_diagnostic(
            coarse,
            mixture,
            candidate,
            [*entropy, 98],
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
        return 0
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
        return 0
    _, initial, truths, _, function = fixture
    n, blocks = len(truths[0]["mean"]), len(truths)
    p, entropy = execution_plan(plan, parent, n), row["fitting_entropy"]
    physical = restore_protective_mixture(row["physical_geometry"], initial, p)
    if row["physical_geometry"]["entropy"] != [*entropy, 90]:
        raise ValueError("physical fitting domain differs")
    x, logw, reuse = combined.reused_map_samples(physical, initial, p)
    mapping, record = transport.fit(
        x, logw, order=plan["order"], ridge=plan["relative_ridge"], entropy=[*entropy, 91]
    )
    error = float(np.max(np.abs(mapping.forward(mapping.inverse(x)) - x)))
    if (
        json_bytes(reuse) != json_bytes(row["map_reuse"])
        or json_bytes(record) != json_bytes(row["map"])
        or row["log_jacobian"] != mapping.log_jacobian
        or row["round_trip_maximum_absolute_error"] != error
        or not np.allclose(mapping.forward(mapping.inverse(x)), x, rtol=1e-10, atol=1e-10)
    ):
        raise ValueError("map, reused source evidence or round trip differs")
    latent = combined.latent_proposal(
        len(initial.mean), plan["latent_central_mass"], plan["latent_df"]
    )
    base = restore_family(
        row["arms"]["baseline"]["fit"],
        physical,
        entropy=[*entropy, 92],
        plan=p,
        settings=plan,
        contrasts=n,
        blocks=blocks,
        width=blocks * (1 + 4 * n),
    )
    fitted = restore_family(
        row["latent_fit"],
        latent,
        entropy=[*entropy, 94],
        plan=p,
        settings=plan,
        contrasts=n,
        blocks=blocks,
        width=blocks * (1 + 4 * n),
    )
    _, w, _, y = combined.cached_batch(row["physical_cache"], base, physical, p)
    if json_bytes((w @ y).tolist()) != json_bytes(row["training_reference"]):
        raise ValueError("shared training reference differs")
    mixture = combined.ProtectedTransport(physical, latent, mapping, plan["physical_mass"])
    joint = combined.fit_joint(
        mixture, base, fitted, row["physical_cache"], row["latent_cache"], p, [*entropy, 95]
    )
    if json_bytes(joint.record()) != json_bytes(row["arms"]["candidate"]["fit"]):
        raise ValueError("combined coefficients or cache binding differs")
    if set(row["arms"]) != {"baseline", "candidate"}:
        raise ValueError("both comparator arms required")
    transform = ratio_transform(row["training_reference"], n, blocks)
    verification_calls = 0

    def coarse(x, q):
        nonlocal verification_calls
        verification_calls += len(x)
        return (
            np.asarray(function(x, q))
            * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
        )

    for name, geometry, digest, masses, diagnostic in (
        (
            "baseline",
            physical.diagnostics,
            sampling_hash(physical),
            [v[0] for v in physical.components(METHOD)],
            parent_study.diagnostic(
                coarse,
                physical,
                base,
                [*entropy, 97],
                plan["diagnostic_nodes_per_component"],
                transform,
            ),
        ),
        (
            "candidate",
            mixture.state(),
            sha256(json_bytes(mixture.state())),
            mixture.masses,
            combined_diagnostic(
                coarse,
                mixture,
                joint,
                [*entropy, 98],
                plan["diagnostic_nodes_per_component"],
                transform,
            ),
        ),
    ):
        arm = row["arms"][name]
        if (
            json_bytes(arm["geometry"]) != json_bytes(geometry)
            or arm["sampling_sha256"] != digest
            or arm["allocation_entropy"] != [*entropy, 93 if name == "baseline" else 96]
            or arm["mixture_masses"] != masses
            or json_bytes(arm["diagnostic"]) != json_bytes(diagnostic)
            or arm["allocation"]
            != pilot_allocation(
                np.asarray(arm["pilot_plain"]), np.asarray(arm["pilot_controlled"]), masses, p
            )
        ):
            raise ValueError("full arm identity, diagnostic or allocation differs")
    stages = row["work_stages"]
    expected = dict(
        physical_geometry=row["physical_geometry"]["fit_work"]["total"],
        map_reuse=0,
        joint_fit=0,
        physical_fit=p["training_nodes"],
        latent_fit=p["training_nodes"],
        baseline_allocation=len(physical.components(METHOD))
        * p["allocation_replicates"]
        * p["allocation_component_nodes"],
        candidate_allocation=len(mixture.parts)
        * p["allocation_replicates"]
        * p["allocation_component_nodes"],
        baseline_diagnostic=len(physical.components(METHOD))
        * plan["diagnostic_nodes_per_component"],
        candidate_diagnostic=len(mixture.parts) * plan["diagnostic_nodes_per_component"],
    )
    if (
        stages != expected
        or sum(stages.values()) != work["total"]
        or row["prospective_standalone_target_calls"] != standalone_calls(stages, p)
    ):
        raise ValueError("real reuse, charged work or standalone projection differs")
    if work["total"] + verification_calls > plan["maximum_diagnostic_target_evaluations"]:
        raise ValueError("construction plus semantic verification exceeds work cap")
    return verification_calls


def build(output, plan, revision, *, stops=None, progress=print):
    parent, cases = fixtures(plan)
    if stops and not output.compare:
        raise ValueError("saved stops only permitted during read-only replay")
    started, stored, objects, timings = perf_counter(), 0, {}, {}
    verification_calls = 0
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
            verification_calls += validate(row, cases[i], plan, parent, i, j)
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
        semantic_verification_target_calls=verification_calls,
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
    verification_calls = 0
    for i in plan["targets"]:
        for j in range(plan["trials"]):
            row = previous.decode(output, m["objects"][f"{i}/{j}"])
            verification_calls += validate(row, cases[i], plan, parent, i, j)
            rows[str(i)].append(row)
    if m["semantic_verification_target_calls"] != verification_calls:
        raise ValueError("semantic verification work differs")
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
    parser.add_argument("command", choices=("build", "verify", "replay", "analyze"))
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
        if args.command == "analyze":
            from scripts.analyze_transport import diagnose

            result = dict(
                report_id=args.digest,
                source_sha256=m["source_sha256"],
                semantic_verification_target_calls=m["semantic_verification_target_calls"],
                decision=m["decision"],
                summaries=m["summaries"],
                cases={i: diagnose(v) for i, v in rows.items()},
                target_evaluations=sum(
                    r.get("work", {}).get("total", 0) for v in rows.values() for r in v
                ),
                numerical_certified=False,
                ranking_ready=False,
            )
            print(json.dumps(result, indent=2))
            return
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
