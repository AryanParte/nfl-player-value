"""Offline, source-bound selection screen with full independent randomized estimates."""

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

from nfl_value.component_allocation import component_integrals, weighted_total
from nfl_value.conditional_cli import environment
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.protective_mixture import restore_protective_mixture
from nfl_value.tail_controls import tail_proposal
from nfl_value.two_level_reference import combine
from scripts import family_study, inner_residual_study as storage
from scripts import protected_transport as blend, protected_transport_study as fit
from scripts import training_selection as rule, transport_study as physical
from scripts.amortized_controls import ratio_transform
from scripts.family_controls import restore_family
from scripts.family_targets import FamilyTarget
from scripts.triangular_transport import TriangularMap

CONFIG = "config/training-selection-v1.json"
PLAN_HASH = "7a347b0cd70b29f0c49b5e794ddde169484d482b35f9a3617552216772f3afbc"
FILES = ("scripts/training_selection.py", "scripts/training_selection_study.py")


def source_hash():
    return sha256(json_bytes({p: sha256(Path(p).read_bytes()) for p in FILES}))


def plans():
    settings = json.loads(Path(CONFIG).read_bytes())
    if sha256(json_bytes(settings)) != PLAN_HASH:
        raise ValueError("selection study differs from frozen policy")
    original = json.loads(Path(settings["parent_plan"]).read_bytes())
    if (
        sha256(json_bytes(original)) != settings["parent_sha256"]
        or fit.source_hash() != settings["parent_source_sha256"]
    ):
        raise ValueError("protected producer or plan differs")
    fit.require_plan(original)
    # Only the new seed and the size of the two training splits change.
    training = {
        **original,
        "base_seed": settings["base_seed"],
        "diagnostic_nodes_per_component": settings["selection_nodes"],
    }
    return settings, original, training


def fixtures(settings, original):
    parent, cases = fit.fixtures(original)
    family = json.loads(Path(settings["family_plan"]).read_bytes())
    if family_study.require_plan(family) != parent:
        raise ValueError("reference and training integration policies differ")
    for key, spec in settings["new_targets"].items():
        target = FamilyTarget(spec, family["family"])
        truths = target.exact()
        cases[int(key)] = (
            target,
            tail_proposal(),
            truths,
            target.masses.tolist(),
            target.integrand(truths),
        )
    if set(cases) != set(settings["targets"]):
        raise ValueError("all frozen geometries required")
    references = {
        str(i): storage.truth_check(case[0], case[2], settings) for i, case in cases.items()
    }
    return parent, cases, references


def representations(training, initial, p, plan):
    entropy = training["fitting_entropy"]
    q0 = restore_protective_mixture(training["physical_geometry"], initial, p)
    latent = blend.latent_proposal(
        len(initial.mean), plan["latent_central_mass"], plan["latent_df"]
    )
    mapping = TriangularMap(**training["map"]["state"])
    q = blend.ProtectedTransport(q0, latent, mapping, plan["physical_mass"])
    kwargs = dict(plan=p, settings=plan, contrasts=8, blocks=3, width=99)
    base = restore_family(training["arms"]["baseline"]["fit"], q0, entropy=[*entropy, 92], **kwargs)
    other = restore_family(training["latent_fit"], latent, entropy=[*entropy, 94], **kwargs)
    joint = blend.fit_joint(
        q, base, other, training["physical_cache"], training["latent_cache"], p, [*entropy, 95]
    )
    if json_bytes(joint.record()) != json_bytes(training["arms"]["candidate"]["fit"]):
        raise ValueError("selected controls differ from training")
    return {"baseline": (q0, base), "candidate": (q, joint)}


def held_out(coarse, models, train, entropy, nodes):
    transform = ratio_transform(train["training_reference"], 8, 3)
    result = {}
    for j, (key, diagnostic) in enumerate(
        (("baseline", physical.diagnostic), ("candidate", fit.combined_diagnostic))
    ):
        arm = train["arms"][key]
        result[key] = dict(
            mixture_masses=arm["mixture_masses"],
            allocation=arm["allocation"],
            diagnostic=diagnostic(coarse, *models[key], [*entropy, j], nodes, transform),
        )
    return result


def integrate(coarse, fine, models, train, selected, entropy, p):
    sampling, fitted = models[selected]
    calc = component_integrals if selected == "baseline" else blend.component_integrals
    reps = p["replicates"]
    counts = train["arms"][selected]["allocation"]["counts"]
    first = calc(
        coarse, sampling, entropy=[*entropy, 0], replicates=reps, counts=counts, fitted=fitted
    )
    correction_counts = [p["correction_nodes_per_replicate"] // 8] * 8
    if sum(correction_counts) != p["correction_nodes_per_replicate"]:
        raise ValueError("complete physical correction allocation required")
    second = component_integrals(
        lambda x, q: fine(x, q) - coarse(x, q),
        models["baseline"][0],
        entropy=[*entropy, 1],
        replicates=reps,
        counts=correction_counts,
    )
    return dict(
        entropy=entropy,
        selected=selected,
        counts=counts,
        correction_counts=correction_counts,
        coarse=first["controlled_components"].tolist(),
        correction=second["plain_components"].tolist(),
    )


def reconstruct(record, train, selected, entropy, p):
    arm = train["arms"][selected]
    if (
        record["entropy"] != entropy
        or record["selected"] != selected
        or record["counts"] != arm["allocation"]["counts"]
        or record["correction_counts"] != [p["correction_nodes_per_replicate"] // 8] * 8
    ):
        raise ValueError("integration domain, representation or allocation differs")
    values = []
    for field, source in (("coarse", arm), ("correction", train["arms"]["baseline"])):
        masses = source["mixture_masses"]
        if np.shape(record[field]) != (p["replicates"], len(masses), 99):
            raise ValueError("complete replicate, component and family dimensions required")
        values.append(weighted_total(record[field], masses))
    return tuple(values)


def trial(case, settings, plan, parent, i, j):
    started = perf_counter()
    p = fit.execution_plan(plan, parent, 8)
    seed = settings["base_seed"]
    row = dict(target=i, trial=j, status="failed")
    train, _ = fit.trial(case, plan, parent, i, j)
    row["training"] = train
    if train["status"] != "complete":
        row.update(failed_stage="training", error=train["error"], calls=train["work"]["total"])
        return row
    work = Work(p)
    work.started = started
    stage = "selection"

    def fine(x, q):
        work.charge("fine", len(x))
        return case[-1](x, q)

    def coarse(x, q):
        work.charge(stage, len(x))
        return (
            case[-1](x, q) * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
        )

    try:
        work.charge("training", train["work"]["total"])
        ledger = rule.cost(train["work_stages"]["physical_geometry"], p, settings)
        row["cost"] = ledger
        if (
            train["work"]["total"] != ledger["training"]
            or ledger["standalone"] > plan["maximum_prospective_standalone_target_evaluations"]
            or ledger["total"] > p["maximum_target_evaluations"]
        ):
            raise ValueError("training or full work exceeds policy")
        row["choice"] = rule.choose(
            train["arms"], budget=p["nodes_per_replicate"], minimum=p["allocation_minimum_nodes"]
        )
        selected = row["choice"]["selected"]
        models = representations(train, case[1], p, plan)
        stage = "evaluation"
        row["holdout"] = held_out(
            coarse, models, train, [seed, 2, i, j], settings["evaluation_nodes"]
        )
        stage = "integration"
        domain = [seed, 3, i, j]
        record = integrate(coarse, fine, models, train, selected, domain, p)
        row["integration"] = record
        raw = combine(*reconstruct(record, train, selected, domain, p))
        stage = "assessment"
        row["assessment"] = family_study.assess(raw, 8, case[3])
        stage = "verification"

        def check_selection(x, q):
            work.charge("selection_check", len(x))
            return case[-1](x, q)

        verified = fit.validate(train, (*case[:-1], check_selection), plan, parent, i, j)
        if verified != work.counts["selection_check"]:
            raise ValueError("selection verification counts differ")
        if json_bytes(
            held_out(coarse, models, train, [seed, 2, i, j], settings["evaluation_nodes"])
        ) != json_bytes(row["holdout"]):
            raise ValueError("independent diagnostic did not reconstruct")
        correction = p["replicates"] * p["correction_nodes_per_replicate"]
        if (
            work.counts
            != dict(
                training=ledger["training"],
                evaluation=ledger["evaluation"],
                integration=ledger["integration"] - correction,
                fine=correction,
                selection_check=ledger["selection"],
                verification=ledger["evaluation"],
            )
            or work.total != ledger["total"]
        ):
            raise ValueError("measured target calls differ from complete ledger")
        if perf_counter() - started > plan["maximum_seconds_per_trial"]:
            raise ValueError("trial time limit")
        row["status"] = "complete"
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        row.update(error=str(exc), failed_stage=stage)
    row.update(calls=work.total, charges=work.counts)
    return row


def sketch(row):
    """Keep a small review record. Full training and component arrays stay in the store."""
    data = {
        k: row[k]
        for k in ("target", "trial", "status", "calls", "failed_stage", "error")
        if k in row
    }
    if row["status"] != "complete":
        return data
    a = row["assessment"]
    data.update(
        selected=row["choice"]["selected"],
        training_losses=row["choice"]["prior_losses"],
        standalone=row["cost"]["standalone"],
        precision=a["precision_passed"],
        covered=a["simultaneous_covered"],
        wrong_rejected=a["wrong_endpoints_rejected"],
        maximum_tolerance_ratio=a["maximum_tolerance_ratio"],
        energies={
            name: physical.energy(arm)["residual"].tolist() for name, arm in row["holdout"].items()
        },
    )
    return data


def summarize(rows, settings, plan):
    if [(r["target"], r["trial"]) for r in rows] != [
        (i, j) for i in settings["targets"] for j in range(settings["trials"])
    ]:
        raise ValueError("missing, duplicate or unordered trials")
    if any(r["status"] not in ("complete", "failed", "unattempted") for r in rows):
        raise ValueError("unrecognized construction status")
    result = {}
    for i in settings["targets"]:
        group = [r for r in rows if r["target"] == i]
        ok = [r for r in group if r["status"] == "complete"]
        d = dict(
            requested=len(group),
            complete=len(ok),
            failed=sum(r["status"] == "failed" for r in group),
            unattempted=sum(r["status"] == "unattempted" for r in group),
            blended=sum(r["selected"] == "candidate" for r in ok),
            precise=sum(r["precision"] for r in ok),
            covered=sum(r["covered"] for r in ok),
            wrong_rejected=sum(r["wrong_rejected"] for r in ok),
            passed=False,
        )
        result[str(i)] = d
        if len(ok) != len(group):
            continue
        b, c, s = [
            np.array([r["energies"][r["selected"] if k == "selected" else k] for r in ok])
            for k in ("baseline", "candidate", "selected")
        ]
        if (
            b.shape != (len(ok), 99)
            or b.shape != c.shape
            or b.shape != s.shape
            or not np.isfinite([b, c, s]).all()
            or min(b.min(), c.min(), s.min()) < 0
        ):
            raise ValueError("complete finite nonnegative holdout energies required")
        base = b.sum(axis=0)
        chosen = s.sum(axis=0)
        if base.sum() <= 0 or np.any((base == 0) & (chosen > 0)):
            d.update(zero_baseline_failure=True)
            continue
        limit = plan[
            "maximum_curved_energy_ratio"
            if i in settings["curved"]
            else "maximum_mixture_energy_ratio"
        ]
        ratio = float(chosen.sum() / base.sum())
        worst = float(np.divide(chosen, base, out=np.zeros_like(base), where=base > 0).max())
        best = np.minimum(b.sum(axis=1), c.sum(axis=1))
        maximum = max(r["standalone"] for r in ok)
        calls = max(r["calls"] for r in ok)
        d.update(
            selected_ratio=ratio,
            worst_coordinate=worst,
            all_blend_ratio=float(c.sum() / base.sum()),
            hindsight_ratio=float(best.sum() / base.sum()),
            worse_choices=int(np.sum(s.sum(axis=1) > best)),
            maximum_standalone=maximum,
            maximum_calls=calls,
            passed=bool(
                ratio <= limit
                and worst <= plan["maximum_coordinate_variance_ratio"]
                and maximum <= plan["maximum_prospective_standalone_target_evaluations"]
                and calls <= plan["maximum_diagnostic_target_evaluations"]
                and d["precise"] >= len(group) * settings["minimum_precision_fraction"]
                and d["wrong_rejected"] == len(group)
            ),
        )
    return result


def manifest(settings, plan, revision, references, objects, rows):
    summaries = summarize(rows, settings, plan)
    return dict(
        experiment=settings["experiment"],
        settings=settings,
        plan_sha256=PLAN_HASH,
        source_sha256=source_hash(),
        revision=revision,
        environment=environment({"plan_version": 2}),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        references=references,
        objects=objects,
        summaries=summaries,
        decision="eligible_for_powered_design"
        if all(d["passed"] for d in summaries.values())
        else "reject",
        calls=sum(r["calls"] for r in rows),
        ranking_ready=False,
        numerical_certified=False,
    )


def run(store, settings, plan, parent, cases, references, revision, *, saved=None):
    if store.compare != (saved is not None):
        raise ValueError("saved stops only on read-only replay")
    start = perf_counter()
    rows, objects, stored = [], {}, 0
    for i in settings["targets"]:
        for j in range(settings["trials"]):
            key = f"{i}/{j}"
            stop = None
            if saved is not None:
                original = storage.decode(store, saved["objects"][key])
                if original["status"] == "unattempted":
                    stop = original["error"]
                    if stop not in ("storage limit", "aggregate time limit"):
                        raise ValueError("unknown saved stop")
            elif perf_counter() - start >= plan["maximum_seconds_total"]:
                stop = "aggregate time limit"
            elif (
                stored + storage.MAX_RECORD_BYTES + storage.MANIFEST_RESERVE
                > plan["maximum_stored_bytes"]
                or shutil.disk_usage(store.root).free
                - storage.MAX_RECORD_BYTES
                - storage.MANIFEST_RESERVE
                < plan["minimum_free_bytes"]
            ):
                stop = "storage limit"
            if stop:
                row = dict(target=i, trial=j, status="unattempted", error=stop, calls=0)
            else:
                row = trial(cases[i], settings, plan, parent, i, j)
            body, digest, size = storage.encode(row)
            objects[key] = dict(sha256=store.put(body), logical_sha256=digest, logical_bytes=size)
            if saved is not None and objects[key] != saved["objects"][key]:
                raise ValueError("replayed construction differs")
            stored += len(body)
            rows.append(sketch(row))
            print(key, row["status"], row.get("error", ""), file=sys.stderr, flush=True)
    m = manifest(settings, plan, revision, references, objects, rows)
    body = json_bytes(m)
    if stored + len(body) > plan["maximum_stored_bytes"]:
        raise ValueError("study storage exceeded")
    digest = store.put(body, manifest=True)
    store.verify_inventory(
        {("objects", v["sha256"]) for v in objects.values()} | {("manifests", digest)}
    )
    return dict(
        report_id=digest,
        decision=m["decision"],
        calls=m["calls"],
        summaries=m["summaries"],
        stored_bytes=stored + len(body),
        seconds=perf_counter() - start,
    )


def read_manifest(store, digest, settings):
    saved = json.loads(store.read(digest, manifest=True))
    if (
        saved["settings"] != settings
        or saved["plan_sha256"] != PLAN_HASH
        or saved["source_sha256"] != source_hash()
        or saved["environment"] != environment({"plan_version": 2})
        or saved["zlib"] != zlib.ZLIB_RUNTIME_VERSION
        or saved["ranking_ready"] is not False
        or saved["numerical_certified"] is not False
        or set(saved["objects"])
        != {f"{i}/{j}" for i in settings["targets"] for j in range(settings["trials"])}
    ):
        raise ValueError("study identity or complete inventory differs")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in saved["objects"].values()} | {("manifests", digest)}
    )
    return saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "replay"))
    parser.add_argument("--store", required=True)
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    settings, original, plan = plans()
    store = EvidenceStore(args.store, compare=args.command == "replay")
    saved = None
    if store.compare:
        if not args.digest:
            parser.error("saved digest required")
        saved = read_manifest(store, args.digest, settings)
        revision = saved["revision"]
    else:
        if args.digest or (store.root.exists() and any(store.root.iterdir())):
            raise ValueError("new empty study store required")
        if subprocess.check_output(
            [
                "git",
                "status",
                "--porcelain",
                "--untracked-files=all",
                "--",
                *FILES,
                CONFIG,
                "docs/TRAINING_SELECTION_DESIGN.md",
                "docs/TRAINING_SELECTION_STUDY.md",
            ]
        ):
            raise ValueError("commit design and producer before evaluation")
        revision = fit.producer_revision()
        store.root.mkdir(parents=True, exist_ok=True)
    parent, cases, references = fixtures(settings, original)
    result = run(store, settings, plan, parent, cases, references, revision, saved=saved)
    if store.compare and result["report_id"] != args.digest:
        raise ValueError("exact manifest reconstruction differs")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
