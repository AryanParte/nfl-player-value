"""Independent decision arithmetic, complete evidence and unchanged trial execution."""

from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import json
import multiprocessing
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scipy.stats import binom, beta

from nfl_value.coarse_control_study import archive, kernel_hash
from nfl_value.ingestion import json_bytes
from nfl_value.mode_preflight import experiment
from nfl_value.powered_reference import (
    EvidenceStore,
    batch_plan,
    build,
    compact,
    decision,
    keys,
    require_plan,
    run_batch,
    validated_batches,
)
from nfl_value.study_blocks import put_case, read_case
from test_confirmation_study import fixture


def plan():
    return json.loads(Path("config/powered-reference-validation-v1.json").read_text())


def small():
    p, fixtures = fixture()
    s = {
        **plan(),
        "base_seed": 42,
        "batches": 2,
        "trials_per_batch": 2,
        "trials_per_case": 4,
        "known_targets": [0, 1],
        "workers": 2,
    }
    return s, p, fixtures


class PoweredTests(unittest.TestCase):
    def test_frozen_plan_preserves_candidate_and_separates_random_domains(self):
        s = plan()
        p = require_plan(s)
        self.assertEqual(s["trials_per_case"], s["batches"] * s["trials_per_batch"])
        self.assertEqual(s["trials_per_case"] * len(s["known_targets"]), 13824)
        entropies = set()
        for b in range(s["batches"]):
            view = batch_plan(s, p, b)
            changes = {k for k in p if p[k] != view[k]}
            self.assertEqual(changes, {"base_seed", "trials", "maximum_seconds_total"})
            self.assertEqual(view["control_svd_policy"], "gesdd_then_verified_gesvd_v1")
            for i in s["known_targets"]:
                for j in range(s["trials_per_batch"]):
                    entropies.add((view["base_seed"], 0, i, j))
        self.assertEqual(len(entropies), 13824)
        self.assertNotIn(p["base_seed"], {x[0] for x in entropies})
        for k, v in [
            ("base_seed", 42),
            ("trials_per_case", 512),
            ("workers", 5),
            ("coverage_lower_bound", 0.8),
            ("ranking_ready", True),
        ]:
            with self.subTest(key=k), self.assertRaisesRegex(ValueError, "frozen"):
                require_plan({**s, k: v})
        for b in (-1, s["batches"], True, 0.5):
            with self.assertRaises(ValueError):
                batch_plan(s, p, b)

    def test_decision_matches_independent_binomial_calculation(self):
        s, n = plan(), 768
        rows = [
            dict(
                status="complete",
                precision_passed=True,
                simultaneous_covered=i < 733,
                marginal_covered=[i < 726] * 7,
                wrong_endpoints_rejected=True,
                bounds=dict(estimate=[1, 0, 0, 0.025, 0.025, 0.975, 0.975]),
                replicate_mass_maximum_share=0.03,
            )
            for i in range(n)
        ]
        d = decision(rows, s)
        self.assertTrue(d["passed"])
        self.assertAlmostEqual(
            d["simultaneous_coverage_one_sided_95_lower"],
            beta.ppf(0.05, 733, n - 733 + 1),
            places=13,
        )
        self.assertAlmostEqual(d["joint_undercoverage_pvalue"], binom.cdf(733, n, 0.95), places=13)
        self.assertAlmostEqual(
            d["marginal_undercoverage_pvalues"][0], binom.cdf(726, n, 0.95), places=13
        )
        for change in (
            "negative_control",
            "precision",
            "joint_floor",
            "marginal",
            "failed",
            "unattempted",
        ):
            bad = deepcopy(rows)
            if change == "negative_control":
                bad[0]["wrong_endpoints_rejected"] = False
            elif change == "precision":
                for r in bad[:77]:
                    r["precision_passed"] = False
            elif change == "joint_floor":
                for r in bad[690:]:
                    r["simultaneous_covered"] = False
            elif change == "marginal":
                for r in bad[690:]:
                    r["marginal_covered"][3] = False
            else:
                bad[0] = dict(status=change)
            with self.subTest(change=change):
                result = decision(bad, s)
                self.assertFalse(result["passed"])
                self.assertEqual(result["trials"], n)
                self.assertEqual(result["iid_binomial_interpretation"], change != "unattempted")
        with self.assertRaisesRegex(ValueError, "denominator"):
            decision(rows[:-1], s)
        self.assertFalse(decision([dict(status="failed")] * n, s)["passed"])

    def test_serial_and_spawned_batches_match_original_trial_engine(self):
        s, p, fixtures = small()
        with tempfile.TemporaryDirectory() as folder:
            output = EvidenceStore(folder)
            expected = {}
            for i, b in keys(s):
                view = batch_plan(s, p, b)
                with (
                    patch("nfl_value.mode_preflight.validate_plan"),
                    patch("nfl_value.mode_preflight.inputs", return_value=fixtures),
                ):
                    old, _ = experiment(view)
                e, records, _ = run_batch(output, s, p, fixtures, i, b)
                original = next(c for c in old["cases"] if c["target"] == i)
                self.assertEqual(read_case(output, e["object"]), original)
                self.assertEqual(records, [compact(r) for r in original["records"]])
                expected[i, b] = (e, records)
            # The child receives an explicit deterministic synthetic fixture;
            # CI never needs archived synthetic stores or live NFL downloads.
            with ProcessPoolExecutor(
                max_workers=2, mp_context=multiprocessing.get_context("spawn")
            ) as pool:
                futures = [
                    pool.submit(
                        run_batch, EvidenceStore(folder, compare=True), s, p, fixtures, i, b
                    )
                    for i, b in reversed(keys(s))
                ]
                for future in futures:
                    e, records, _ = future.result()
                    self.assertEqual((e, records), expected[e["target"], e["batch"]])

    def test_complete_reconstruction_and_fail_closed_manifest_validation(self):
        s, p, fixtures = small()
        original_sockets = (socket.socket, socket.create_connection, socket.getaddrinfo)
        try:
            with (
                tempfile.TemporaryDirectory() as folder,
                patch("nfl_value.powered_reference.require_plan", return_value=p),
                patch("nfl_value.powered_reference.inputs", return_value=fixtures),
            ):
                output = EvidenceStore(folder)
                rid, m, _ = build(output, s, "a" * 40, kernel_hash(), workers=1)
                self.assertEqual(len(list(validated_batches(output, rid))), 4)
                before = {f: f.stat().st_mtime_ns for f in Path(folder).rglob("*") if f.is_file()}
                repeated, replayed, _ = build(
                    EvidenceStore(folder, compare=True), s, "a" * 40, kernel_hash(), workers=1
                )
                self.assertEqual(repeated, rid)
                self.assertEqual(replayed, m)
                self.assertEqual(before, {f: f.stat().st_mtime_ns for f in before})
                for change in (
                    "omit",
                    "duplicate",
                    "reverse",
                    "summary",
                    "kernel",
                    "admit",
                    "seed",
                ):
                    bad = deepcopy(m)
                    if change == "omit":
                        bad["batches"].pop()
                    elif change == "duplicate":
                        bad["batches"][1] = bad["batches"][0]
                    elif change == "reverse":
                        bad["batches"].reverse()
                    elif change == "summary":
                        bad["decisions"]["0"]["precision_fraction"] = -1
                    elif change == "kernel":
                        bad["kernel_sha256"] = "0" * 64
                    elif change == "admit":
                        bad["ranking_ready"] = True
                    else:
                        bad["batches"][0]["object"] = bad["batches"][1]["object"]
                    with self.subTest(change=change), self.assertRaises(ValueError):
                        list(validated_batches(output, output.put(json_bytes(bad), manifest=True)))
                case = read_case(output, m["batches"][0]["object"])
                case["records"][0]["fit"]["control_svd"]["fallback"] = "yes"
                bad = deepcopy(m)
                bad["batches"][0]["object"] = put_case(output, case)
                with self.assertRaises(ValueError):
                    list(validated_batches(output, output.put(json_bytes(bad), manifest=True)))
                with patch("nfl_value.coarse_control_study.archive_inputs") as access:
                    with self.assertRaises(ValueError):
                        archive(output, rid)
                    access.assert_not_called()
                with self.assertRaisesRegex(ValueError, "source differs"):
                    build(output, s, "a" * 40, "0" * 64)
                with self.assertRaisesRegex(ValueError, "worker count"):
                    build(output, s, "a" * 40, kernel_hash(), workers=3)
        finally:
            socket.socket, socket.create_connection, socket.getaddrinfo = original_sockets

    def test_replay_cannot_fill_missing_or_corrupt_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            output = EvidenceStore(folder)
            digest = output.put(b"original")
            replay = EvidenceStore(folder, compare=True)
            self.assertEqual(replay.put(b"original"), digest)
            replay.verify_inventory(replay.seen)
            with self.assertRaises(FileNotFoundError):
                replay.put(b"missing")
            self.assertEqual(len(list((Path(folder) / "objects").iterdir())), 1)
            extra = output.put(b"unexpected")
            with self.assertRaisesRegex(ValueError, "inventory"):
                replay.verify_inventory(replay.seen)
            output._path(extra).unlink()
            output._path(digest).write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                replay.put(b"original")

    def test_time_limit_keeps_every_identity_and_cannot_pass(self):
        s, p, fixtures = small()
        s["maximum_seconds_per_batch"] = 0
        with (
            tempfile.TemporaryDirectory() as folder,
            patch("nfl_value.powered_reference.trial") as calculate,
        ):
            output = EvidenceStore(folder)
            e, records, _ = run_batch(output, s, p, fixtures, 0, 1)
            calculate.assert_not_called()
            case = read_case(output, e["object"])
            self.assertEqual(
                [r["entropy"] for r in case["records"]], [[43, 0, 0, j] for j in range(2)]
            )
            d = decision(records * 2, s)
            self.assertEqual(d["unattempted"], 4)
            self.assertFalse(d["passed"])
            self.assertFalse(d["iid_binomial_interpretation"])


if __name__ == "__main__":
    unittest.main()
