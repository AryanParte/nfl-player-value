"""Prospective paired selector. The historical producers remain source-bound."""

import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from time import perf_counter

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import fitted_paired_loss as paired, training_selection_study as parent

CONFIG = "config/paired-selection-v1.json"
POLICY_SHA = "0476ef90f6e8392a8ba6f89efdedba12e611f5ef538c6faaf07e07890da8eaf1"
FILES = (
    "scripts/paired_selection_study.py",
    "scripts/fitted_paired_loss.py",
    "scripts/paired_training_loss.py",
)


def source():
    return {name: sha256(Path(name).read_bytes()) for name in FILES}


def plans():
    raw = Path(CONFIG).read_bytes()
    settings = json.loads(raw)
    old, protected, _ = parent.plans()
    if (
        sha256(raw) != POLICY_SHA
        or parent.source_hash() != settings["parent_source_sha256"]
        or settings["evaluation_nodes"] != protected["diagnostic_nodes_per_component"]
        or settings["nets"] != 2
    ):
        raise ValueError("paired plan or parent producer differs")
    # Both fresh fixtures and the six old regression fixtures use the same inherited family.
    combined = {**old, **settings, "new_targets": {**old["new_targets"], **settings["new_targets"]}}
    return combined, protected, {**protected, "base_seed": settings["base_seed"]}


def split(record):
    """Remove the producer's independent diagnostics before restoring either fitted model."""
    training = {**record, "arms": {}}
    holdout = {}
    for key in paired.ARMS:
        arm = dict(record["arms"][key])
        diagnostic = arm.pop("diagnostic")
        training["arms"][key] = arm
        holdout[key] = dict(
            diagnostic=diagnostic,
            mixture_masses=arm["mixture_masses"],
            allocation=arm["allocation"],
        )
    return training, holdout


def trial(case, settings, plan, rules, i, j):
    started = perf_counter()
    p = parent.fit.execution_plan(plan, rules, 8)
    work = Work(p)
    seed = settings["base_seed"]
    record, _ = parent.fit.trial(case, plan, rules, i, j)
    row = dict(target=i, trial=j, status="failed", training=record, calls=record["work"]["total"])
    if record["status"] != "complete":
        return dict(row, failed_stage="fit", error=record["error"])
    stage = "fit_audit"

    def coarse(x, q):
        work.charge(stage, len(x))
        y = case[-1](x, q)
        return y * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]

    def fine(x, q):
        work.charge("fine", len(x))
        return case[-1](x, q)

    def verify(x, q):
        work.charge("holdout_check", len(x))
        return case[-1](x, q)

    try:
        train, holdout = split(record)
        row.update(training=train, holdout=holdout)
        work.charge("fit_and_holdout", record["work"]["total"])
        work.started = started
        ledger = parent.rule.cost(train["work_stages"]["physical_geometry"], p, settings)
        row["cost"] = ledger
        fit_calls = ledger["training"] - ledger["selection"] + ledger["evaluation"]
        if (
            work.total != fit_calls
            or ledger["standalone"] > plan["maximum_prospective_standalone_target_evaluations"]
            or ledger["total"] > p["maximum_target_evaluations"]
        ):
            raise ValueError("work ledger exceeds policy or differs from fitting cost")
        models = parent.representations(train, case[1], p, plan)
        counts = {k: train["arms"][k]["allocation"]["counts"] for k in paired.ARMS}

        def select():
            return paired.selection(
                coarse,
                models,
                train["training_reference"],
                counts,
                [seed, 4, i, j],
                settings["selection_nodes"],
                p,
            )

        stage = "selection"
        selection = select()
        row.update(selection=selection, choice=selection["choice"])
        winner = selection["choice"]["selected"]
        stage = "integration"
        domain = [seed, 3, i, j]
        integrals = parent.integrate(coarse, fine, models, train, winner, domain, p)
        row["integration"] = integrals
        draws = parent.combine(*parent.reconstruct(integrals, train, winner, domain, p))
        row["assessment"] = parent.family_study.assess(draws, 8, case[3])
        stage = "selection_check"
        if json_bytes(select()) != json_bytes(selection):
            raise ValueError("paired selection failed to reconstruct")
        stage = "holdout_check"
        verified = parent.fit.validate(record, (*case[:-1], verify), plan, rules, i, j)
        correction = p["replicates"] * p["correction_nodes_per_replicate"]
        if (
            verified != ledger["evaluation"]
            or work.counts
            != dict(
                fit_and_holdout=fit_calls,
                selection=ledger["selection"],
                integration=ledger["integration"] - correction,
                fine=correction,
                selection_check=ledger["selection"],
                holdout_check=ledger["evaluation"],
            )
            or work.total != ledger["total"]
        ):
            raise ValueError("charged stages differ from planned costs")
        if perf_counter() - started > plan["maximum_seconds_per_trial"]:
            raise ValueError("trial time limit")
        row["status"] = "complete"
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
        row.update(failed_stage=stage, error=str(exc))
    row.update(charges=work.counts, calls=work.total)
    return row


def manifest(settings, plan, revision, references, objects, rows):
    summary = parent.manifest(settings, plan, revision, references, objects, rows)
    return {
        **summary,
        "plan_sha256": POLICY_SHA,
        "source_sha256": sha256(json_bytes(source())),
        "parent_plan_sha256": parent.PLAN_HASH,
    }


def read(store, digest, settings, plan):
    m = json.loads(store.read(digest, manifest=True))
    keys = {f"{i}/{j}" for i in settings["targets"] for j in range(settings["trials"])}
    if set(m["objects"]) != keys or m["settings"] != settings:
        raise ValueError("complete study inventory or settings differ")
    rows = []
    for i in settings["targets"]:
        for j in range(settings["trials"]):
            r = parent.storage.decode(store, m["objects"][f"{i}/{j}"])
            if (r["target"], r["trial"]) != (i, j):
                raise ValueError("study identity differs")
            if r["status"] == "complete":
                s = r["selection"]
                if (
                    s["entropy"] != [settings["base_seed"], 4, i, j]
                    or s["nodes"] != settings["selection_nodes"]
                    or paired.choose(s["weighted"]) != r["choice"]
                    or r["choice"] != s["choice"]
                ):
                    raise ValueError("paired training evidence differs")
            rows.append(parent.sketch(r))
    expected = manifest(settings, plan, m["revision"], m["references"], m["objects"], rows)
    if json_bytes(expected) != json_bytes(m):
        raise ValueError("study decision, environment or producer differs")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in m["objects"].values()} | {("manifests", digest)}
    )
    return m


def run(store, settings, plan, rules, cases, references, revision, *, saved=None):
    if store.compare != (saved is not None):
        raise ValueError("a saved inventory is required only for read-only replay")
    start = perf_counter()
    rows, objects, stored = [], {}, 0
    reserve = parent.storage.MAX_RECORD_BYTES + parent.storage.MANIFEST_RESERVE
    for i in settings["targets"]:
        for j in range(settings["trials"]):
            key = f"{i}/{j}"
            stop = None
            if saved is not None:
                original = parent.storage.decode(store, saved["objects"][key])
                if original["status"] == "unattempted":
                    stop = original["error"]
                    if stop not in ("storage limit", "aggregate time limit"):
                        raise ValueError("unknown saved stop")
            elif perf_counter() - start >= plan["maximum_seconds_total"]:
                stop = "aggregate time limit"
            elif (
                stored + reserve > plan["maximum_stored_bytes"]
                or shutil.disk_usage(store.root).free - reserve < plan["minimum_free_bytes"]
            ):
                stop = "storage limit"
            if stop:
                row = dict(target=i, trial=j, status="unattempted", error=stop, calls=0)
            else:
                row = trial(cases[i], settings, plan, rules, i, j)
            body, logical, size = parent.storage.encode(row)
            objects[key] = dict(sha256=store.put(body), logical_sha256=logical, logical_bytes=size)
            if saved is not None and objects[key] != saved["objects"][key]:
                raise ValueError("paired trial does not reproduce")
            stored += len(body)
            rows.append(parent.sketch(row))
            print(key, row["status"], row.get("error", ""), file=sys.stderr, flush=True)
    m = manifest(settings, plan, revision, references, objects, rows)
    body = json_bytes(m)
    if stored + len(body) > plan["maximum_stored_bytes"]:
        raise ValueError("study storage limit exceeded")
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("command", choices=("build", "replay"))
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    settings, protected, plan = plans()
    store = EvidenceStore(args.store, compare=args.command == "replay")
    saved = None
    if store.compare:
        if not args.digest:
            parser.error("expected a saved manifest digest")
        saved = read(store, args.digest, settings, plan)
        revision = saved["revision"]
    else:
        if args.digest or (store.root.exists() and any(store.root.iterdir())):
            parser.error("new empty study store required")
        if subprocess.check_output(
            [
                "git",
                "status",
                "--porcelain",
                "--untracked-files=all",
                "--",
                "scripts",
                "config",
                "docs/PAIRED_SELECTION_STUDY.md",
            ]
        ):
            raise ValueError("commit design and producer before evaluation")
        revision = parent.fit.producer_revision()
        store.root.mkdir(parents=True, exist_ok=True)
    rules, cases, references = parent.fixtures(settings, protected)
    result = run(store, settings, plan, rules, cases, references, revision, saved=saved)
    if store.compare and result["report_id"] != args.digest:
        raise ValueError("study manifest does not reproduce")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
