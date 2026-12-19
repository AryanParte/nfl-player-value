"""Append one blinded batch, or audit the authenticated prefix without new draws."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import multiprocessing
import os
from pathlib import Path
import re
import shutil
from time import perf_counter

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore
from scripts import (
    gradient_candidate as core,
    gradient_parity as parity,
    gradient_verdict as verdict,
)
from scripts.gradient_parity import storage

ROOT = Path("data/derived/gradient-confirmation-v1")
LEDGER = Path("docs/audits/gradient-confirmation-v1.jsonl")
CONFIG = Path("config/gradient-confirmation-v1.json")
DESIGN = Path("docs/GRADIENT_CONFIRMATION_DESIGN.md")
PROBE = Path("docs/audits/2026-12-19-gradient-parity.json")
THREADS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")


def inputs():
    _, plan, p, family, previous = parity.inputs()
    cfg = json.loads(CONFIG.read_bytes())
    receipt = json.loads(PROBE.read_bytes())
    files = (CONFIG, DESIGN, PROBE, Path(__file__), Path(verdict.__file__))
    hashes = {f.name: sha256(f.read_bytes()) for f in files}
    if (
        hashes[CONFIG.name] != "c1d02f326b458a9381a8238b312d674a65c22d46e077d741e3ec278a32e6d7be"
        or hashes[DESIGN.name] != "4907a986f859ca717e29723c39e6d579799566bbfb9cec53892367ad9a396739"
        or hashes[PROBE.name] != cfg["parity_sha256"]
        or not receipt["passed"]
        or receipt["exact_replays"] != 4
        or json_bytes(receipt["identity"]) != json_bytes(previous)
        or any(os.environ.get(k) != "1" for k in THREADS)
        or cfg["maximum_target_calls"] != plan["maximum_prospective_standalone_target_evaluations"]
        or cfg["maximum_seconds_per_trial"] != p["maximum_seconds_per_trial"]
        or cfg["trials_per_case"] != verdict.N
        or cfg["trials_per_batch"] != verdict.BATCH
        or list(map(int, cfg["targets"])) != list(verdict.TARGETS)
    ):
        raise ValueError("frozen study, numerical environment or producer differs")
    return cfg, plan, p, family, hashes


def validate(row, cfg, p, family, i, j):
    ids = (row["seed"], row["target"], row["trial"])
    if any(type(x) is not int for x in ids) or ids != (cfg["base_seed"], i, j):
        raise ValueError("record is outside the assigned randomization domain")
    if row["status"] == "complete":
        core.verify(row, p, family, cfg["targets"][str(i)], cfg["base_seed"], i, j)
    elif (
        type(row["calls"]) is not int
        or any(type(x) is not int or x <= 0 for x in row["charges"].values())
        or row["calls"] != sum(row["charges"].values())
        or not 0 <= row["calls"] <= cfg["maximum_target_calls"]
        or (row["status"] == "unattempted" and row["calls"])
    ):
        raise ValueError("invalid failure accounting")
    verdict.compact(row)


def partition(index, lane, root, hashes, deadline, originals):
    """A deterministic slice of the batch. No fit or draw is shared across trials."""
    cfg, plan, p, family, current = inputs()
    if current != hashes:
        raise ValueError("worker source drift")
    replay = originals is not None
    store = EvidenceStore(root, compare=replay)
    i, trials = verdict.identities(index)
    fixture, truth = core.fixture(cfg["targets"][str(i)], p, family)
    entries = {}
    # Partition the byte reserve too, so workers cannot collectively overrun it.
    remaining = (cfg["maximum_bytes_per_batch"] - storage.MANIFEST_RESERVE) // cfg["workers"]
    for j in trials[lane :: cfg["workers"]]:
        original = storage.decode(store, originals[j]) if replay else None
        if replay and perf_counter() >= deadline:
            raise ValueError("replay budget exhausted, retain batch for review")
        if replay and original["status"] == "unattempted":
            row = original
        elif not replay and perf_counter() >= deadline:
            row = dict(
                seed=cfg["base_seed"],
                target=i,
                trial=j,
                status="unattempted",
                error="batch loop exhausted",
                calls=0,
                charges={},
            )
        else:
            row = core.candidate(fixture, plan, p, cfg["base_seed"], i, j)
        encoded = storage.encode(row)
        remaining -= len(encoded[0])
        if (
            remaining < 0
            or shutil.disk_usage(root).free - len(encoded[0]) < cfg["minimum_free_bytes"]
        ):
            raise ValueError("storage limit, retain partial batch for integrity review")
        entries[j] = parity.entry(store, encoded)
        if replay:
            if entries[j] != originals[j]:
                raise ValueError("record differs on exact replay")
            validate(original, cfg, p, family, i, j)
    return truth, entries


def execute(index, root, hashes, cfg, originals=None):
    start = perf_counter()
    deadline = start + cfg["maximum_seconds_per_pass"]
    with ProcessPoolExecutor(
        max_workers=cfg["workers"],
        mp_context=multiprocessing.get_context("spawn"),
        initializer=parity.offline,
    ) as pool:
        tasks = [
            pool.submit(partition, index, lane, root, hashes, deadline, originals)
            for lane in range(cfg["workers"])
        ]
        results = [task.result() for task in tasks]
    truth = results[0][0]
    trials = {}
    for check, rows in results:
        if check != truth or trials.keys() & rows.keys():
            raise ValueError("workers disagree on truth or overlap")
        trials.update(rows)
    if sorted(trials) != list(verdict.identities(index)[1]):
        raise ValueError("worker coverage is incomplete")
    return truth, trials, perf_counter() - start


def folder(root, index):
    return root / f"batch-{index:03d}"


def audit(store, index, receipt, hashes, cfg):
    digest = receipt["manifest"]
    raw = store.read(digest, manifest=True)
    manifest = json.loads(raw)
    case, trials = verdict.identities(index)
    entries = manifest["entries"]
    if (
        type(receipt["batch"]) is not int
        or receipt["batch"] != index
        or manifest["batch"] != index
        or manifest["case"] != case
        or manifest["hashes"] != hashes
        or manifest["revision"] != receipt["revision"]
        or not re.fullmatch("[a-f0-9]{40}", manifest["revision"])
        or manifest["truth"]["maximum_error"] > 1e-8
        or not 0 < receipt["build_seconds"] <= cfg["maximum_seconds_per_pass"]
        or not 0 < receipt["replay_seconds"] <= cfg["maximum_seconds_per_pass"]
        or set(entries) != set(map(str, trials))
        or len({entry["sha256"] for entry in entries.values()}) != len(trials)
        or json_bytes(manifest) != raw
    ):
        raise ValueError("invalid confirmation manifest or replay receipt")
    inventory = {("objects", e["sha256"]) for e in entries.values()}
    store.verify_inventory(inventory | {("manifests", digest)})
    size = len(raw) + sum(len(store.read(d)) for _, d in inventory)
    if size != receipt["bytes"] or size > cfg["maximum_bytes_per_batch"]:
        raise ValueError("evidence size mismatch")
    return entries


def prefix(root, ledger, hashes, cfg):
    if ledger.is_symlink() or root.is_symlink():
        raise ValueError("study paths must be local regular entries")
    lines = ledger.read_bytes().splitlines(keepends=True) if ledger.exists() else []
    paths = set(root.iterdir()) if root.exists() else set()
    if len(lines) > verdict.BATCHES or paths != {folder(root, n) for n in range(len(lines))}:
        raise ValueError("missing, interrupted or unreceipted batch, halt for integrity review")
    batches = []
    for index, line in enumerate(lines):
        path = folder(root, index)
        if (
            not line.endswith(b"\n")
            or path.is_symlink()
            or {p.name for p in path.iterdir()} != {"objects", "manifests"}
            or any(p.is_symlink() for p in path.iterdir())
        ):
            raise ValueError("irregular batch or incomplete receipt")
        ref = json.loads(line)
        if line != receipt_line(ref):
            raise ValueError("receipt is not canonical")
        store = EvidenceStore(path, compare=True)
        entries = audit(store, index, ref, hashes, cfg)
        batches.append((store, entries))
    return batches


def receipt_line(receipt):
    return (json.dumps(receipt, sort_keys=True, allow_nan=False) + "\n").encode()


def append(root, ledger, index, revision, cfg, hashes):
    case, trials = verdict.identities(index)
    root.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(root).free < cfg["minimum_free_bytes"] + cfg["maximum_bytes_per_batch"]:
        raise ValueError("insufficient space to reserve batch")
    path = folder(root, index)
    path.mkdir()  # exclusive reservation, including during replay
    truth, entries, seconds = execute(index, path, hashes, cfg)
    body = json_bytes(
        dict(
            revision=revision,
            batch=index,
            case=case,
            hashes=hashes,
            truth=truth,
            entries={str(j): entries[j] for j in trials},
        )
    )
    if len(body) > storage.MANIFEST_RESERVE:
        raise ValueError("manifest exceeds reserved space")
    digest = EvidenceStore(path).put(body, manifest=True)
    size = len(body) + sum(p.stat().st_size for p in (path / "objects").iterdir())
    if seconds > cfg["maximum_seconds_per_pass"] or size > cfg["maximum_bytes_per_batch"]:
        raise ValueError("build budget exceeded, retain evidence for review")
    check, matched, replay = execute(index, path, hashes, cfg, entries)
    if check != truth or entries != matched:
        raise ValueError("batch replay differs")
    receipt = dict(
        batch=index,
        revision=revision,
        manifest=digest,
        bytes=size,
        build_seconds=seconds,
        replay_seconds=replay,
    )
    store = EvidenceStore(path, compare=True)
    saved = audit(store, index, receipt, hashes, cfg)
    with ledger.open("ab") as f:
        f.write(receipt_line(receipt))
        f.flush()
        os.fsync(f.fileno())
    return store, saved


def records(batches, cfg, p, family):
    for index, (store, entries) in enumerate(batches):
        case, trials = verdict.identities(index)
        for j in trials:
            row = storage.decode(store, entries[str(j)])
            validate(row, cfg, p, family, case, j)
            yield case, j, row


def run(index=None):
    cfg, _, p, family, hashes = inputs()
    batches = prefix(ROOT, LEDGER, hashes, cfg)
    if index is not None:
        if index != len(batches):
            raise ValueError("must request exactly the next unrecorded batch")
        revision = parity.clean_revision()
        batches.append(append(ROOT, LEDGER, index, revision, cfg, hashes))
    return verdict.report(len(batches), lambda: records(batches, cfg, p, family))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--next", type=int, help="append only this next zero-based batch")
    parity.offline()
    print(json_bytes(run(parser.parse_args().next)).decode(), end="")
