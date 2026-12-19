"""Known-count and evidence tests, without any confirmation randomizations."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from scripts import gradient_confirmation as study, gradient_verdict as judge
from scripts.independent_power import design


def success():
    yes = [True] * 75
    return dict(
        status="complete",
        assessment=dict(
            covered=yes,
            marginal_covered=yes,
            simultaneous_covered=True,
            precision_passed=True,
            wrong_endpoints_rejected=True,
        ),
    )


def example(joint=896, marginal=896, precision=896):
    trials = {}
    for j in range(896):
        row = success()
        r = row["assessment"]
        r.update(
            covered=[j < joint] + [True] * 74,
            simultaneous_covered=j < joint,
            precision_passed=j < precision,
            marginal_covered=[j < marginal] + [True] * 74,
        )
        trials[j] = judge.compact(row)
    return trials


class DecisionTest(unittest.TestCase):
    def test_global_trial_numbers_and_shapes(self):
        pairs = [(i, j) for b in range(112) for i, r in [judge.identities(b)] for j in r]
        self.assertEqual(len(pairs), 7168)
        self.assertEqual(set(pairs), {(i, j) for i in range(42, 50) for j in range(896)})
        self.assertEqual(pairs[64], (43, 0))
        self.assertEqual(pairs[512], (42, 64))
        for b in (-1, 112, True):
            with self.assertRaises(ValueError):
                judge.identities(b)
        cfg = json.loads(study.CONFIG.read_bytes())
        parent = json.loads(Path(study.core.screen.CONFIG).read_bytes())
        self.assertNotEqual(cfg["base_seed"], parent["base_seed"])
        self.assertEqual({k: cfg["targets"][k] for k in parent["targets"]}, parent["targets"])
        self.assertEqual(design()["selected"]["trials_per_case"], 896)

    def test_exact_joint_marginal_and_precision_boundaries(self):
        self.assertTrue(judge.decide_case(example(830, 822, 807))["passed"])
        for inputs, gate in [
            ((829, 822, 807), "joint_tail"),
            ((830, 821, 807), "marginal_tails"),
            ((830, 822, 806), "precision"),
            ((821, 821, 807), "lower_bound"),
        ]:
            d = judge.decide_case(example(*inputs))
            self.assertFalse(d["passed"])
            self.assertFalse(d["gates"][gate])
        self.assertTrue(judge.decide_case(example(822, 822))["gates"]["lower_bound"])

    def test_missing_trials_controls_and_failures_cannot_pass(self):
        trials = example()
        trials[1]["rejected"] = False
        self.assertFalse(judge.decide_case(trials)["passed"])
        del trials[1]
        with self.assertRaises(ValueError):
            judge.decide_case(trials)
        for status in ("failed", "unattempted"):
            trials[1] = judge.compact(dict(status=status, error="limit"))
            d = judge.decide_case(trials)
            self.assertEqual((d["joint_hits"], d["precise"], d["rejected"]), (895,) * 3)
            self.assertEqual(d["marginal_hits"], [895] * 75)
            self.assertFalse(d["passed"])
        self.assertEqual(judge.decide_case(dict.fromkeys(range(896), trials[1]))["joint_lower"], 0)

    def test_pending_cannot_read_interim_results(self):
        reader = Mock(side_effect=AssertionError)
        for n in (0, 1, 111):
            report = judge.report(n, reader)
            self.assertEqual(report["decision"], "pending")
            self.assertNotIn("cases", report)
            self.assertFalse(report["numerical_certified"] or report["ranking_ready"])
        reader.assert_not_called()

    def test_one_bad_case_blocks_even_if_pooled_results_would_pass(self):
        def rows():
            for i in range(42, 50):
                for j in range(896):
                    yield i, j, success()

        def bad():
            for i, j, r in rows():
                if i == 49 and j < 75:
                    r["assessment"]["marginal_covered"] = [True] * 74 + [False]
                yield i, j, r

        d = judge.report(112, bad)
        self.assertEqual(d["cases"]["49"]["marginal_flags"], [74])
        self.assertEqual(d["decision"], "reject")
        d = judge.report(112, rows)
        self.assertEqual(d["decision"], "transfer_study_only")
        self.assertFalse(d["numerical_certified"] or d["ranking_ready"])
        with self.assertRaises(ValueError):
            judge.report(112, lambda: [(42, 0, success())] * 2)

    def test_inconsistent_families_fail(self):
        for defect in (
            dict(covered=[True] * 74),
            dict(simultaneous_covered=False),
            dict(marginal_covered=[1] * 75),
        ):
            row = success()
            row["assessment"].update(defect)
            with self.assertRaises(ValueError):
                judge.compact(row)


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "study"
        self.ledger = Path(temp.name) / "receipt.jsonl"
        self.cfg = json.loads(study.CONFIG.read_bytes())
        self.cfg["base_seed"] = 12
        self.hashes = {"fake": "test"}
        self.rev = "1" * 40
        self.enterContext(patch.object(study.shutil, "disk_usage", return_value=Mock(free=10**10)))

    def stub(self, index, path, hashes, cfg, originals=None):
        store = study.EvidenceStore(path, compare=originals is not None)
        i, trials = judge.identities(index)

        def encoded(j):
            return study.storage.encode(
                dict(
                    status="failed",
                    trial=j,
                    target=i,
                    seed=12,
                    stage="test",
                    calls=20,
                    charges={"test": 20},
                    error="synthetic failure",
                )
            )

        return {"maximum_error": 0}, {j: study.parity.entry(store, encoded(j)) for j in trials}, 1.0

    def append(self):
        with patch.object(study, "execute", side_effect=self.stub):
            study.append(self.root, self.ledger, 0, self.rev, self.cfg, self.hashes)

    def prefix(self):
        return study.prefix(self.root, self.ledger, self.hashes, self.cfg)

    def test_cli_refuses_batch_skip_and_no_space_before_reserving(self):
        with (
            patch.object(study, "ROOT", self.root),
            patch.object(study, "LEDGER", self.ledger),
            patch.object(study, "inputs", return_value=(self.cfg, {}, {}, {}, self.hashes)),
        ):
            with self.assertRaisesRegex(ValueError, "next unrecorded"):
                study.run(1)
            with patch.object(study.shutil, "disk_usage", return_value=Mock(free=2 * 10**9)):
                with self.assertRaisesRegex(ValueError, "insufficient space"):
                    self.append()
            self.assertEqual(study.run()["recorded"], 0)
            self.assertFalse(self.ledger.exists())

    def test_round_trip_and_corrupted_record(self):
        self.append()
        prefix = self.prefix()
        self.assertEqual(len(list(study.records(prefix, self.cfg, {}, {}))), 64)
        path = next((self.root / "batch-000" / "objects").iterdir())
        path.write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.prefix()

    def test_wrong_trial_wrong_work_or_incomplete_prefix(self):
        row = dict(
            target=42,
            trial=0,
            seed=12,
            calls=11,
            charges=dict(stage=11),
            status="failed",
            error="test",
        )
        for change in (dict(trial=64), dict(seed=23), dict(target=43), dict(calls=0)):
            with self.assertRaises(ValueError):
                study.validate(dict(row, **change), self.cfg, {}, {}, 42, 0)
        self.append()
        with self.assertRaises(FileExistsError):
            self.append()
        self.hashes = {"other": "source"}
        with self.assertRaisesRegex(ValueError, "manifest"):
            self.prefix()
        self.ledger.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "interrupted"):
            self.prefix()

    def test_replay_failure_keeps_evidence_without_advancing(self):
        def divergent(*args):
            truth, entries, elapsed = self.stub(*args)
            if len(args) == 5:
                entries.pop(0)
            return truth, entries, elapsed

        with patch.object(study, "execute", side_effect=divergent):
            with self.assertRaisesRegex(ValueError, "replay"):
                study.append(self.root, self.ledger, 0, self.rev, self.cfg, self.hashes)
        self.assertFalse(self.ledger.exists())
        with self.assertRaisesRegex(ValueError, "unreceipted"):
            self.prefix()

    def test_partition_replays_timeout_as_unattempted_without_new_draws(self):
        with (
            patch.object(study, "inputs", return_value=(self.cfg, {}, {}, {}, self.hashes)),
            patch.object(study.core, "fixture", return_value=(None, {})),
            patch.object(study.core, "candidate", side_effect=AssertionError),
        ):
            self.root.mkdir()
            _, entries = study.partition(8, 1, self.root, self.hashes, 0, None)
            _, replayed = study.partition(8, 1, self.root, self.hashes, float("inf"), entries)
            self.assertEqual(entries, replayed)
            self.assertEqual(sorted(entries), list(range(65, 128, 4)))
