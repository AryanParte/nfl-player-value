"""Manifest lifecycle smoke and exact, fail-closed metadata recovery."""

from concurrent.futures import Future
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from nfl_value.conditional_cli import environment
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from scripts.family_study import FILES, build, read_result
from scripts.recover_family_manifest import (
    ManifestRecoveryStore,
    original_inventory,
    verify_metadata_only_repair,
)
from test_family_study import plan


class ExhaustedPool:
    """Exercise real I/O with a complete, deliberately unattempted experiment."""

    def __init__(self, **_kwargs):
        self.fixtures = {}

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        pass

    def submit(self, _worker, job):
        from scripts.family_study import require_plan
        from scripts.family_targets import fixture

        p = plan()
        target, batch, arm, _deadline = job
        if target not in self.fixtures:
            self.fixtures[target] = fixture(target, p, require_plan(p))
        _, _, truths, masses, _ = self.fixtures[target]
        records = [
            dict(
                status="unattempted",
                trial=j,
                error="aggregate time limit",
                entropy=[p["base_seed"], p["arms"].index(arm), target, j],
                fitting_entropy=[p["base_seed"], 2, target, j],
            )
            for j in range(batch * 8, (batch + 1) * 8)
        ]
        f = Future()
        f.set_result(
            (
                dict(
                    target=target,
                    batch=batch,
                    arm=arm,
                    truths=truths,
                    masses=masses,
                    records=records,
                ),
                0.0,
            )
        )
        return f


class FamilyEvidenceTests(unittest.TestCase):
    def test_recovery_inventory_requires_complete_unique_hash_verified_batches(self):
        p = plan()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store = EvidenceStore(root)
            wanted = {}
            for arm in p["arms"]:
                for target in p["targets"]:
                    for batch in range(p["trials"] // 8):
                        obj = dict(arm=arm, target=target, batch=batch, records=[{}] * 8)
                        key = f"{arm}/{target}/{batch}"
                        wanted[key] = store.put(json_bytes(obj))
            self.assertEqual(original_inventory(root, p), wanted)
            path = root / "objects" / wanted["anchors/16/0"]
            body = path.read_bytes()
            path.unlink()
            with self.assertRaisesRegex(ValueError, "no top-up"):
                original_inventory(root, p)
            path.write_bytes(b"corrupted")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                original_inventory(root, p)
            path.write_bytes(body)
            duplicate = json.loads(body)
            duplicate["extra"] = True
            store.put(json_bytes(duplicate))
            with self.assertRaisesRegex(ValueError, "identity differs"):
                original_inventory(root, p)

    def test_real_manifest_lifecycle_retains_complete_failed_denominators(self):
        with tempfile.TemporaryDirectory() as directory:
            store = EvidenceStore(Path(directory))
            with patch("scripts.family_study.ProcessPoolExecutor", ExhaustedPool):
                digest, manifest, _ = build(store, plan(), "a" * 40)
            self.assertEqual(manifest["environment"], environment({"plan_version": 2}))
            self.assertEqual(len(manifest["objects"]), 64)
            self.assertFalse(manifest["decision"]["progress_to_further_validation"])
            for summary in manifest["summaries"].values():
                self.assertEqual(summary["requested"], 64)
                self.assertEqual(summary["unattempted"], 64)
            verified, _ = read_result(store, digest)
            self.assertEqual(verified, manifest)
            wrong = json.loads(json_bytes(manifest))
            wrong["environment"]["numpy"] = "wrong"
            wrong_digest = store.put(json_bytes(wrong), manifest=True)
            with self.assertRaisesRegex(ValueError, "identity differs"):
                read_result(store, wrong_digest)

    def test_recovery_never_replaces_objects_or_finalizes_partial_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = EvidenceStore(root)
            first = source.put(b"first")
            second = source.put(b"second")
            expected = {("objects", first), ("objects", second)}
            store = ManifestRecoveryStore(root, expected)
            self.assertEqual(store.put(b"first"), first)
            with self.assertRaisesRegex(ValueError, "every original object"):
                store.put(b"manifest", manifest=True)
            with self.assertRaises(FileNotFoundError):
                store.put(b"changed original")
            self.assertEqual(list((root / "manifests").glob("*")), [])
            self.assertEqual(store.put(b"second"), second)
            manifest = store.put(b"manifest", manifest=True)
            store.verify_inventory(expected | {("manifests", manifest)})
            self.assertEqual(source.read(first), b"first")
            with self.assertRaisesRegex(ValueError, "inventory differs"):
                ManifestRecoveryStore(root, expected)

    def test_recovery_source_compatibility_rejects_a_numerical_edit(self):
        # CI checks out a shallow merge, so supply the original bytes locally;
        # the production recovery still resolves the exact original Git commit.
        original = {name: Path(name).read_bytes() for name in FILES}
        original["scripts/family_study.py"] = original["scripts/family_study.py"].replace(
            b'environment({"plan_version": 2})', b"environment()"
        )
        read = Path.read_bytes

        def changed(path):
            return read(path) + (
                b"\n# altered" if str(path) == "scripts/family_controls.py" else b""
            )

        with patch(
            "scripts.recover_family_manifest.subprocess.check_output",
            side_effect=lambda args: original[args[-1].split(":", 1)[1]],
        ):
            verify_metadata_only_repair()
            with patch.object(Path, "read_bytes", changed):
                with self.assertRaisesRegex(ValueError, "only the two environment"):
                    verify_metadata_only_repair()
