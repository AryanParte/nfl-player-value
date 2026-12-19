"""Bounded execution check. No confirmation or NFL data are accessed."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
from pathlib import Path
import shutil
import socket
import subprocess
from time import perf_counter
import zlib

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from nfl_value.repaired_functional import kernel_hash
from scripts import gradient_candidate as core
from scripts.independent_study import storage

CONFIG = "config/gradient-parity-v1.json"
FROZEN = {
    CONFIG: "26f92c3174ec2a787e5db7794fbf032b3f5863c7da2f08c60968c6efba78fc4b",
    "docs/GRADIENT_PARITY_DESIGN.md": "ded2d9e34cc237800abd37d816c4b7b85f84435e31870c0f38527ac99f45de5b",
    "scripts/independent_study.py": "77e34ce6fd211d1c2a47ba2444c6f603674b2a92cbaee6158206ea399a225305",
    "scripts/independent_training.py": "76ba268cb783745b04ba1b6e710a0ffcec2a722246017f0c0a7f0ad94d0db2e3",
    "scripts/independent_coverage.py": "e3cba0aa2305fd179fbfcf84ffe839b2d3dd8b92b11573e15ae680de74652f32",
    "scripts/independent_power.py": "345ef0726435510cc35e46bf4d41f3e6cc720d0b143f5675f2ccf8e736b66e0e",
}
ARMS = ("original", "candidate")


def offline():
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network


def inputs():
    _, plan, p, family, sources = core.screen.plans()
    for path in (*FROZEN, "scripts/gradient_candidate.py", "scripts/gradient_parity.py"):
        sources[path] = sha256(Path(path).read_bytes())
    if any(sources[k] != v for k, v in FROZEN.items()):
        raise ValueError("frozen inputs differ")
    identity = dict(
        sources=sources,
        kernel=kernel_hash(),
        environment=core.parent.environment({"plan_version": 2}),
        zlib=zlib.ZLIB_RUNTIME_VERSION,
    )
    return json.loads(Path(CONFIG).read_bytes()), plan, p, family, identity


def clean_revision():
    if subprocess.check_output(["git", "status", "--porcelain", "--", "scripts", "config"]):
        raise ValueError("commit numerical code and plan before execution")
    return core.parent.fit.producer_revision()


def entry(store, encoded):
    body, digest, size = encoded
    return dict(sha256=store.put(body), logical_sha256=digest, logical_bytes=size)


def compare(store):
    settings, plan, p, family, identity = inputs()
    revision = clean_revision()
    if store.compare or (store.root.exists() and any(store.root.iterdir())):
        raise ValueError("new empty parity store required")
    store.root.mkdir(parents=True, exist_ok=True)
    seed = settings["base_seed"]
    rows = {}
    began = perf_counter()
    used = 0
    reserve = 2 * storage.MAX_RECORD_BYTES + storage.MANIFEST_RESERVE
    for key, spec in settings["targets"].items():
        i = int(key)
        check = dict(status="unattempted", entries={})
        rows[key] = check
        if (
            perf_counter() - began >= plan["maximum_seconds_total"]
            or used + reserve > plan["maximum_stored_bytes"]
            or shutil.disk_usage(store.root).free - reserve < plan["minimum_free_bytes"]
        ):
            check["error"] = "time or storage limit"
            continue
        check.update(status="failed", seconds={}, sizes={})
        try:
            args, check["truth"] = core.fixture(spec, p, family)
            pair = {}
            for arm in ARMS if i % 2 == 0 else ARMS[::-1]:
                start = perf_counter()
                row = (
                    core.candidate(args, plan, p, seed, i, 0)
                    if arm == "candidate"
                    else core.fit.comparison(*args, plan, p, seed, i, 0)
                )
                encoded = storage.encode(row)
                check["seconds"][arm] = perf_counter() - start
                check["sizes"][arm] = len(encoded[0])
                used += len(encoded[0])
                check["entries"][arm] = entry(store, encoded)
                pair[arm] = row
            core.equivalent(pair["original"], pair["candidate"])
            core.verify(pair["candidate"], p, family, spec, seed, i, 0)
            check.update(status="complete", calls=pair["candidate"]["calls"])
        except (ValueError, ArithmeticError) as exc:
            check["error"] = str(exc)
    body = json_bytes(dict(revision=revision, identity=identity, rows=rows))
    if (
        used + len(body) > plan["maximum_stored_bytes"]
        or perf_counter() - began > plan["maximum_seconds_total"]
    ):
        raise ValueError("parity budget exceeded")
    return store.put(body, manifest=True)


def repeat(args):
    root, key, expected = args
    settings, plan, p, family, _ = inputs()
    fixture, _ = core.fixture(settings["targets"][key], p, family)
    start = perf_counter()
    row = core.candidate(fixture, plan, p, settings["base_seed"], int(key), 0)
    encoded = storage.encode(row)
    elapsed = perf_counter() - start
    if entry(EvidenceStore(root, compare=True), encoded) != expected or row["status"] != "complete":
        raise ValueError("candidate replay differs")
    return elapsed


def decision(rows):
    if not rows or any(r["status"] != "complete" for r in rows.values()):
        return dict(passed=False)
    sizes, seconds = (
        {a: sum(v[k][a] for v in rows.values()) for a in ARMS} for k in ("sizes", "seconds")
    )
    return dict(
        sizes=sizes,
        seconds=seconds,
        passed=bool(
            sizes["candidate"] < sizes["original"] and seconds["candidate"] <= seconds["original"]
        ),
    )


def verify(store, digest):
    settings, _, p, family, identity = inputs()
    saved = json.loads(store.read(digest, manifest=True))
    rows = saved["rows"]
    if not store.compare or saved["identity"] != identity or set(rows) != set(settings["targets"]):
        raise ValueError("parity identity differs")
    inventory = {("objects", v["sha256"]) for r in rows.values() for v in r["entries"].values()}
    inventory.add(("manifests", digest))
    store.verify_inventory(inventory)
    tasks = []
    for key, row in rows.items():
        if row["status"] != "complete":
            continue
        left, right = (storage.decode(store, row["entries"][a]) for a in ARMS)
        core.equivalent(left, right)
        core.verify(right, p, family, settings["targets"][key], settings["base_seed"], int(key), 0)
        if right["calls"] != row["calls"] or any(
            len(store.read(row["entries"][a]["sha256"])) != row["sizes"][a] for a in ARMS
        ):
            raise ValueError("stored bytes or work disagree")
        tasks.append((store.root, key, row["entries"]["candidate"]))
    began = perf_counter()
    with ProcessPoolExecutor(
        max_workers=4, mp_context=multiprocessing.get_context("spawn"), initializer=offline
    ) as pool:
        times = list(pool.map(repeat, tasks))
    elapsed = perf_counter() - began
    store.verify_inventory(inventory)
    return dict(
        report_id=digest,
        revision=saved["revision"],
        identity=identity,
        rows=rows,
        parallel_wall_seconds=elapsed,
        worker_seconds=times,
        exact_replays=len(times),
        **decision(rows),
        numerical_certified=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("--verify")
    args = parser.parse_args()
    offline()
    digest = args.verify or compare(EvidenceStore(args.store))
    print(json_bytes(verify(EvidenceStore(args.store, compare=True), digest)).decode(), end="")
