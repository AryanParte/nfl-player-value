"""Independent known answers for the repeated-fit variance audit."""

import unittest
from unittest.mock import patch
from itertools import permutations

import numpy as np

from scripts import gradient_error as diagnostic


def synthetic(shift=0.0):
    values = np.tile(np.array([1.0, -1.0]), 32)
    z = shift + values[:, None] * np.ones((64, 75))
    return dict(moments=diagnostic.moments(z), misses=[], marginal=[])


class MomentTests(unittest.TestCase):
    def test_distinct_pairs_independent_enumeration(self):
        def pairs(x):
            return np.mean([a * b for a, b in permutations(x, 2)], axis=0)

        x = np.array([[-4.0, 2.0, 3.0, 7.0], [1.0, 2.0, 3.0, 0.0], [-8.0, 6.0, 2.0, -2.0]])
        trials = np.stack([diagnostic.moments(row[:, None]) for row in x])
        actual = diagnostic.decomposition(trials)
        self.assertAlmostEqual(actual["directional"][0], pairs(x.mean(1)))
        self.assertAlmostEqual(actual["total_gap"][0], np.mean([pairs(row) for row in x]))
        self.assertAlmostEqual(actual["mse"][0], np.mean(x.mean(1) ** 2))
        self.assertAlmostEqual(actual["reported"][0], np.mean(x.var(1, ddof=1) / 4))
        trials[1, 2, 0] += 1
        with self.assertRaisesRegex(ValueError, "identities"):
            diagnostic.decomposition(trials)

    def test_balanced_noise_and_signed_terms(self):
        # Means -1, 1. Within-fit variance of each mean is 1.
        data = np.array([diagnostic.moments(np.array([[x - 1], [x + 1]])) for x in (-1, 1)])
        result = diagnostic.decomposition(data)
        self.assertEqual(result["directional"][0], -1)
        self.assertEqual(result["variance_gap"][0], 1)
        self.assertEqual(result["total_gap"][0], 0)
        self.assertIsNone(diagnostic.coordinates(data)[0]["omission_range"])

    def test_known_shift_and_zero_width(self):
        row = diagnostic.moments(np.array([[0.0, 3.0], [0.0, 3.0]]))
        data = np.stack([row] * 4)
        result = diagnostic.coordinates(data)
        self.assertEqual(result[1]["directional"], 9)
        self.assertEqual(result[1]["variance_gap"], 0)
        for r in result:
            self.assertIsNone(r["ratio"])
            self.assertIsNone(r["omission_range"])

    def test_influence_range_independent_deleted_fits(self):
        x = np.array([[-1.0, 3.0, 2.0], [0.0, 4.0, 8.0], [-3.0, 3.0, 6.0], [-4.0, -1.0, 4.0]])
        data = np.stack([diagnostic.moments(row[:, None]) for row in x])
        answer = diagnostic.coordinates(data)[0]
        omitted = []
        for j in range(4):
            keep = np.delete(x, j, axis=0)
            omitted.append(np.mean(keep.mean(1) ** 2) / np.mean(keep.var(1, ddof=1) / 3))
        np.testing.assert_allclose(answer["omission_range"], [min(omitted), max(omitted)])
        self.assertEqual(diagnostic.without_each(np.array([1e28, 2.0, 3.0]))[0], 5.0)

    def test_truth_residual_uses_own_observed_mass_then_known_scale(self):
        total = np.zeros((64, 99))
        total[:, 25] = 3.0
        total[:, 34] = 3.0 * 0.025 + 0.5
        total[:, 50] = 0.75
        total[:, 67] = 0.75 * 0.975 - 0.125
        total[:, 75:] = 1.0e8
        z = diagnostic.residuals(total, [1.0, 2.0, 0.5])
        self.assertEqual(z.shape, (64, 75))
        np.testing.assert_allclose(z[:, 25], 0.5)
        np.testing.assert_allclose(z[:, 34], 0.25)
        np.testing.assert_allclose(z[:, 67], -0.25)
        for bad in ([1.0, 0.0, 0.5], [1.0, 0.5], [np.inf, 2.0, 0.5]):
            with self.assertRaises(ValueError):
                diagnostic.residuals(total, bad)

    def test_paired_correction_and_assessment(self):
        truth = [1.0, 2.0, 0.5]
        target, den, *_ = diagnostic.screen.parent.family_study.expected_family(8, truth)
        total = np.zeros((64, 99))
        total[:, :75] = target
        for k, w in enumerate(den):
            if w >= 0:
                total[:, k] *= target[w]
        # Avoid degenerate decimal CDF intervals in this cancellation fixture.
        # The target mean and its correction remain exactly representable.
        for k in range(75):
            if k % 25 >= 9:
                total[:, k] += np.tile([1 / 1024, -1 / 1024], 32)
        total[:, 1] = np.tile([0.25, -0.25], 32)
        correction = np.zeros_like(total)
        correction[:, 1] = -total[:, 1]
        assessment = diagnostic.screen.parent.family_study.assess(total, 8, truth)
        record = diagnostic.trial(total - correction, correction, truth, assessment)
        self.assertAlmostEqual(record["moments"][1, 1], 0.25**2 / 63)
        # A saved assessment that agrees on replay still has to pass
        # independent truth inversion. Simulate an endpoint rounding miss.
        assessment["covered"][9] = False
        assessment["simultaneous_covered"] = False
        with patch.object(diagnostic.screen.parent.family_study, "assess", return_value=assessment):
            with self.assertRaisesRegex(ValueError, "inversion"):
                diagnostic.trial(total - correction, correction, truth, assessment)
        assessment["covered"][0] = False
        with self.assertRaisesRegex(ValueError, "assessment"):
            diagnostic.trial(total - correction, correction, truth, assessment)

    def test_misses_and_incomplete_fits(self):
        trials = {0: synthetic(1), 1: None, 2: synthetic(2), 3: synthetic(-6)}
        trials[3].update(misses=[67], marginal=[67])
        result = diagnostic.describe(trials, 4)
        self.assertEqual(result["joint_hits"], 2)
        self.assertEqual(result["marginal_hits"][67], 2)
        self.assertEqual(result["failed"], [1])
        self.assertEqual(result["misses"][0]["trial"], 3)
        self.assertAlmostEqual(result["misses"][0]["error_vs_other_median"], 4)
        self.assertAlmostEqual(result["misses"][0]["se_vs_other_median"], 1)
        self.assertEqual(result["groups"]["mass"]["count"], 3)
        self.assertEqual(result["groups"]["lower"]["count"], 24)
        self.assertEqual(
            diagnostic.describe({0: None, 1: synthetic()}, 2)["status"], "insufficient"
        )
        with self.assertRaisesRegex(ValueError, "identity"):
            diagnostic.describe(trials, 5)

    def test_exact_weight_controls_with_equal_second_moments(self):
        rows = diagnostic.control.controls()
        rare, balanced = rows["rare"], rows["symmetric"]
        for r in rows.values():
            self.assertAlmostEqual(r["mse"], 0.0001 / 64)
            self.assertEqual(r["reported"], r["mse"])
            self.assertLessEqual(r["marginal"], r["simultaneous_component"])
        self.assertAlmostEqual(rare["no_jump"], 0.975**64)
        self.assertLessEqual(rare["simultaneous_component"], 1 - rare["no_jump"])
        self.assertGreater(balanced["marginal"], rare["simultaneous_component"])

    def test_only_complete_evidence_may_reconcile_failure_counts(self):
        study = diagnostic.study
        failed = dict(status="failed", error="fixed failure", stage="fixture")
        with (
            patch.object(study, "inputs", return_value=({}, None, {}, {}, {})),
            patch.object(study, "prefix", return_value=[None] * 112),
            patch.object(study, "LEDGER") as ledger,
            patch.object(study, "records") as records,
        ):
            ledger.read_bytes.return_value = b"synthetic"

            def cases():
                return ((i, j, failed) for i in range(42, 50) for j in range(896))

            records.return_value = cases()
            result = diagnostic.confirmation()
            for case in result["cases"].values():
                self.assertEqual(case["gradient"]["status"], "insufficient")
                self.assertEqual(len(case["gradient"]["failed"]), 896)
            records.return_value = [(42, 0, failed), (42, 0, failed)]
            with self.assertRaisesRegex(ValueError, "repeated"):
                diagnostic.confirmation()

    def test_receipt_keeps_misses_and_warning_without_mutating_full_report(self):
        inputs = {j: synthetic(j) for j in range(4)}
        inputs[2].update(misses=[21], marginal=[21])
        case = diagnostic.describe(inputs, 4)
        report = dict(
            scope="consumed_screen", cases={"43": {"gradient": case}, "45": {"gradient": case}}
        )
        body = diagnostic.json_bytes(report)
        result = diagnostic.compact(report)
        self.assertEqual(diagnostic.json_bytes(report), body)
        self.assertEqual(result["full_sha256"], diagnostic.sha256(body))
        for key, expected in [("43", [21]), ("45", [0, 21])]:
            row = result["cases"][key]["gradient"]
            self.assertEqual([x["coordinate"] for x in row["selected"]], expected)
            self.assertNotIn("coordinates", row)
            self.assertEqual(row["misses"], case["misses"])
        self.assertEqual(result["scope"], "consumed_screen")

    def test_partial_confirmation_never_decodes_or_decides(self):
        study = diagnostic.study
        with (
            patch.object(study, "inputs", return_value=({}, None, {}, {}, {})),
            patch.object(study, "prefix", return_value=[None] * 111),
            patch.object(study, "records", side_effect=AssertionError) as records,
            patch.object(study.verdict, "report", side_effect=AssertionError) as report,
        ):
            with self.assertRaisesRegex(ValueError, "pending"):
                diagnostic.confirmation()
            records.assert_not_called()
            report.assert_not_called()
