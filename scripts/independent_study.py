"""Frozen independent training experiment. Synthetic data only, offline build or replay."""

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
from scripts import gradient_study as previous
from scripts.gradient_comparison import parent, rename
from scripts.independent_training import comparison

CONFIG = "config/independent-training-v1.json"
FROZEN = {
    CONFIG: "405f0b17753d3afb7f9f249c7e7e5852532dcd5b370dcc4ffaf9a8b45ab67e23",
    "docs/INDEPENDENT_TRAINING_DESIGN.md": "f5eeca543184002c3ef15f3a3e33f4a6ca6ffffcc7316fb90d7c02ed59f91349",
    "docs/TRAINING_RISK_IDENTITY.md": "7992a231bdcd84dcd6bcf4d6afa49ca3a531c05b8db340e574bfcf7642aff3e7",
    "scripts/training_risk.py": "b16b99d664d7e783a979995320e86ac448384159a53638ffe378df03f4100639",
    "scripts/gradient_comparison.py": "07af2dcf1bfa8ce7905030af722d0c3b55fc44fe284bf32738041e06091a698c",
    "scripts/gradient_study.py": "51cbb07a1f5f595c537dfa419f56e818a4128f452ffe08fd0060cec7de5c25d9",
    "scripts/gradient_family.py": "4072027cf54e35fe5e691ac0da37d8469270f4fdccd06435e3f7c79f18ec74e9",
    "scripts/analyze_gradient_study.py": "59ba3d805e237e6cf49099f75f5062c2ed42194c029eafa6fffdd5aa33532e4a",
}
storage = previous.storage


def plans():
    _, plan, p, family, files = previous.plans()
    for name in (*FROZEN, "scripts/independent_training.py", "scripts/independent_study.py"):
        files[name] = sha256(Path(name).read_bytes())
    if any(files[k] != v for k, v in FROZEN.items()):
        raise ValueError("frozen risk checks, study or comparison source changed")
    settings = json.loads(Path(CONFIG).read_bytes())
    if p["maximum_target_evaluations"] != 200000 or p["training_nodes"] != 2048:
        raise ValueError("unexpected study budget")
    return settings, plan, p, family, files


def summarize(sketches, spec, settings, plan):
    # Restore the pinned two-arm decision without changing either gate.
    if [r["trial"] for r in sketches] != list(range(settings["trials"])):
        raise ValueError("complete trial identities required")
    return rename(previous.paired.summarize(sketches, spec["kind"], settings, plan))


def run(store, digest):
    settings, plan, p, family, files = plans()
    saved = None
    if store.compare:
        saved = json.loads(store.read(digest, manifest=True))
        if saved["settings"] != settings or saved["sources"] != files:
            raise ValueError("frozen experiment differs")
        revision = saved["revision"]
    else:
        if digest or (store.root.exists() and any(store.root.iterdir())):
            raise ValueError("empty new store required")
        if subprocess.check_output(
            ["git", "status", "--porcelain", "--", "scripts", "config", *files]
        ):
            raise ValueError("commit the design and producer before build")
        revision = parent.fit.producer_revision()
        store.root.mkdir(parents=True, exist_ok=True)
    objects, summaries, references, cases = {}, {}, {}, {}
    for i, spec in settings["targets"].items():
        target = parent.FamilyTarget(spec, family)
        truth = target.exact()
        references[i] = storage.truth_check(target, truth, settings)
        cases[i] = (
            target,
            previous.GradientFamily(target, truth, p["known_surrogate_amplitude"]),
            target.integrand(truth),
        )
    reserve = storage.MAX_RECORD_BYTES + storage.MANIFEST_RESERVE
    start = perf_counter()
    stored = calls = 0
    for i, args in cases.items():
        sketches = []
        for j in range(settings["trials"]):
            key = f"{i}/{j}"
            stop = None
            if saved is not None:
                original = storage.decode(store, saved["objects"][key])
                if original["status"] == "unattempted":
                    stop = original["error"]
                    if stop not in ("time", "storage"):
                        raise ValueError("unrecognized stop")
                del original
            elif perf_counter() - start >= plan["maximum_seconds_total"]:
                stop = "time"
            elif (
                stored + reserve > plan["maximum_stored_bytes"]
                or shutil.disk_usage(store.root).free < reserve + plan["minimum_free_bytes"]
            ):
                stop = "storage"
            row = (
                dict(trial=j, target=int(i), calls=0, status="unattempted", error=stop)
                if stop
                else comparison(*args, plan, p, settings["base_seed"], int(i), j)
            )
            body, logical, size = storage.encode(row)
            entry = dict(sha256=store.put(body), logical_sha256=logical, logical_bytes=size)
            if saved is not None and entry != saved["objects"][key]:
                raise ValueError("trial replay differs")
            objects[key] = entry
            calls += row["calls"]
            stored += len(body)
            sketches.append(previous.sketch(row))
            print(key, row["status"], row.get("error", ""), file=sys.stderr, flush=True)
            del row
        summaries[i] = summarize(sketches, settings["targets"][i], settings, plan)
    decision = (
        "eligible_for_powered_design" if all(v["passed"] for v in summaries.values()) else "reject"
    )
    report = dict(
        settings=settings,
        sources=files,
        revision=revision,
        environment=parent.environment({"plan_version": 2}),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
        references=references,
        summaries=summaries,
        objects=objects,
        calls=calls,
        decision=decision,
    )
    payload = json_bytes(report)
    stored += len(payload)
    if stored > plan["maximum_stored_bytes"]:
        raise ValueError("storage cap exceeded")
    report_id = store.put(payload, manifest=True)
    if store.compare and report_id != digest:
        raise ValueError("manifest replay differs")
    store.verify_inventory(
        {("objects", v["sha256"]) for v in objects.values()} | {("manifests", report_id)}
    )
    return dict(
        report_id=report_id,
        decision=decision,
        calls=calls,
        stored_bytes=stored,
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
