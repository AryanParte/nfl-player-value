"""Frozen 32-fit gradient comparison with byte-identical offline replay."""

import argparse
import json
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from time import perf_counter
import zlib

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts import within_stratum_study as paired
from scripts.gradient_family import GradientFamily
from scripts.gradient_comparison import comparison, rename

CONFIG = "config/gradient-controls-v1.json"
DESIGN = "docs/GRADIENT_CONTROL_STUDY.md"
PREFLIGHT = "docs/audits/2026-12-17-gradient-preflight.json"
SOURCES = (
    CONFIG,
    DESIGN,
    PREFLIGHT,
    "scripts/gradient_family.py",
    "scripts/gradient_comparison.py",
    "scripts/gradient_study.py",
    "scripts/within_stratum_span.py",
    "scripts/within_stratum_study.py",
)
storage = paired.parent.storage


def plans():
    files = {name: sha256(Path(name).read_bytes()) for name in SOURCES}
    settings = json.loads(Path(CONFIG).read_bytes())
    receipt = json.loads(Path(PREFLIGHT).read_bytes())
    if (
        files[CONFIG] != "75c253edb35c5776103591041f45a87dd53a77f5fb517097aa4be0d13c889826"
        or files[DESIGN] != "e110404cb2dc131ba57a9e6f77a023c6df94ae752bbad2d5ac31da18f03b8ad2"
        or files[PREFLIGHT] != settings["preflight_sha256"]
        or files["scripts/within_stratum_study.py"] != settings["paired_source_sha256"]
        or receipt["result"]["passed"] is not True
        or any(sha256(Path(f).read_bytes()) != v for f, v in receipt["source_sha256"].items())
    ):
        raise ValueError("gradient design, parent or preflight differs")
    _, plan, p, family = paired.plans()
    return settings, plan, p, family, files


def sketch(row):
    keep = dict(trial=row["trial"], status=row["status"])
    if row["status"] == "complete":
        for field in ("holdout", "assessment"):
            keep[field] = rename(row[field], reverse=True)
    return keep


def run(store, digest):
    settings, plan, p, family, files = plans()
    saved = None
    if store.compare:
        saved = json.loads(store.read(digest, manifest=True))
        revision = saved["revision"]
    else:
        if digest or (store.root.exists() and any(store.root.iterdir())):
            raise ValueError("empty new store required")
        if subprocess.check_output(
            ["git", "status", "--porcelain", "--", "scripts", "config", DESIGN, PREFLIGHT]
        ):
            raise ValueError("commit design and producer first")
        revision = paired.parent.fit.producer_revision()
        store.root.mkdir(parents=True, exist_ok=True)
    references, cases = {}, {}
    for key, spec in settings["targets"].items():
        target = paired.parent.FamilyTarget(spec, family)
        truth = target.exact()
        references[key] = storage.truth_check(target, truth, settings)
        cases[key] = (
            target,
            GradientFamily(target, truth, p["known_surrogate_amplitude"]),
            target.integrand(truth),
        )
    start = perf_counter()
    reserve = storage.MAX_RECORD_BYTES + storage.MANIFEST_RESERVE
    calls = stored = 0
    objects, summaries = {}, {}
    for i, args in cases.items():
        group = []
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
                stored + reserve > plan["maximum_stored_bytes"]
                or shutil.disk_usage(store.root).free - reserve < plan["minimum_free_bytes"]
            ):
                stop = "storage limit"
            if stop:
                row = dict(target=int(i), trial=j, status="unattempted", error=stop, calls=0)
            else:
                row = comparison(*args, plan, p, settings["base_seed"], int(i), j)
            body, logical, size = storage.encode(row)
            entry = dict(sha256=store.put(body), logical_sha256=logical, logical_bytes=size)
            if saved is not None and entry != saved["objects"][key]:
                raise ValueError("paired trial differs")
            calls += row["calls"]
            stored += len(body)
            objects[key] = entry
            group.append(sketch(row))
            print(key, row["status"], row.get("error", ""), file=sys.stderr, flush=True)
        summaries[i] = rename(
            paired.summarize(group, settings["targets"][i]["kind"], settings, plan)
        )
    decision = (
        "eligible_for_powered_design" if all(v["passed"] for v in summaries.values()) else "reject"
    )
    payload = json_bytes(
        dict(
            settings=settings,
            sources=files,
            revision=revision,
            environment=paired.parent.environment({"plan_version": 2}),
            zlib=zlib.ZLIB_RUNTIME_VERSION,
            references=references,
            summaries=summaries,
            objects=objects,
            calls=calls,
            decision=decision,
        )
    )
    if stored + len(payload) > plan["maximum_stored_bytes"]:
        raise ValueError("storage budget exceeded")
    report_id = store.put(payload, manifest=True)
    if store.compare and report_id != digest:
        raise ValueError("manifest differs")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in objects.values()} | {("manifests", report_id)}
    )
    return dict(
        report_id=report_id,
        decision=decision,
        calls=calls,
        stored_bytes=stored + len(payload),
        seconds=perf_counter() - start,
        summaries=summaries,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("command", choices=("build", "replay"))
    parser.add_argument("digest", nargs="?")
    args = parser.parse_args()
    if bool(args.digest) != (args.command == "replay"):
        parser.error("digest required only for read-only replay")
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(
        json.dumps(
            run(EvidenceStore(args.store, compare=args.command == "replay"), args.digest),
            indent=2,
            allow_nan=False,
        )
    )
