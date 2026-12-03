"""Reconstruct complete original batches before repairing final metadata only."""

import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.family_study import FILES, build, producer_revision, require_plan, source_hash

ORIGINAL_REVISION = "5dc5b5bbbe10b8db0d3100766936f6745ec5916f"
ORIGINAL_SOURCE = "d8f551f18f33c1e3c7dd3816f4bf5c652ad58eddd762a733a840a1ede0f84fed"


def verify_metadata_only_repair():
    original = {
        name: subprocess.check_output(["git", "show", f"{ORIGINAL_REVISION}:{name}"])
        for name in FILES
    }
    if sha256(json_bytes({k: sha256(v) for k, v in original.items()})) != ORIGINAL_SOURCE:
        raise ValueError("original numerical producer differs")
    for name, body in original.items():
        if name == "scripts/family_study.py":
            if body.count(b"environment()") != 2:
                raise ValueError("expected two missing environment arguments")
            body = body.replace(b"environment()", b'environment({"plan_version": 2})')
        if Path(name).read_bytes() != body:
            raise ValueError("recovery permits only the two environment metadata arguments")


class ManifestRecoveryStore(EvidenceStore):
    """Original objects are read-only; publish only after every byte matches."""

    def __init__(self, root, expected):
        super().__init__(root, compare=True)
        self.expected = expected
        self.verify_inventory(expected)

    def put(self, body, *, manifest=False):
        if not manifest:
            return super().put(body)
        if self.seen != self.expected:
            raise ValueError("cannot finalize before reconstructing every original object")
        self.verify_inventory(self.expected)
        digest = SnapshotStore.put(self, body, manifest=True)
        self.seen.add(("manifests", digest))
        return digest


def original_inventory(root, plan):
    source = EvidenceStore(root)
    wanted = {
        f"{a}/{i}/{b}"
        for a in plan["arms"]
        for i in plan["targets"]
        for b in range(plan["trials"] // 8)
    }
    objects = {}
    for path in (root / "objects").glob("*"):
        body = source.read(path.name)
        obj = json.loads(body)
        key = f"{obj['arm']}/{obj['target']}/{obj['batch']}"
        if key in objects or key not in wanted or len(obj["records"]) != 8:
            raise ValueError("original complete batch identity differs")
        objects[key] = path.name
    if set(objects) != wanted:
        raise ValueError("complete original batch universe required; no top-up recovery")
    return objects


def recover(root, progress):
    verify_metadata_only_repair()
    plan = json.loads(Path("config/family-control-preflight-v1.json").read_bytes())
    require_plan(plan)
    objects = original_inventory(root, plan)
    expected = {("objects", digest) for digest in objects.values()}
    output = ManifestRecoveryStore(root, expected)
    revision = producer_revision()
    digest, manifest, timings = build(output, plan, revision, progress=progress)
    if manifest["objects"] != objects:
        raise ValueError("original batch mapping differs from reconstruction")
    return dict(
        report_id=digest,
        original_code_revision=ORIGINAL_REVISION,
        original_source_sha256=ORIGINAL_SOURCE,
        reconstructed_code_revision=revision,
        reconstructed_source_sha256=source_hash(),
        only_source_change="two environment metadata arguments; no numerical change",
        original_objects_sha256=sha256(json_bytes(objects)),
        original_objects=len(objects),
        all_original_batches_reconstructed_exactly=True,
        recovery_wrote_only_missing_manifest=True,
        independent_new_trials=0,
        summaries=manifest["summaries"],
        decision=manifest["decision"],
        timings=timings,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path)
    args = parser.parse_args(argv)
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    try:
        result = recover(args.store, lambda s: print(s, file=sys.stderr, flush=True))
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Metadata recovery failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
