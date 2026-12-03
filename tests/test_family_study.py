"""Independent known answers, full denominators and immutable comparison checks."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

import numpy as np
from scipy.stats import binomtest

from nfl_value.ingestion import json_bytes
from scripts.family_study import (
    assess,
    decide,
    expected_family,
    require_plan,
    summarize,
    trial,
    validate_record,
)
from scripts.family_targets import FamilyTarget, fixture
from test_confirmation_study import fixture as small_policy


def plan():
    return json.loads(Path("config/family-control-preflight-v1.json").read_bytes())


class FamilyStudyTests(unittest.TestCase):
    def test_frozen_policy_binds_kernel_complete_cases_and_fixed_work(self):
        p = plan()
        parent = require_plan(p)
        self.assertEqual(parent["nodes_per_replicate"], 2048)
        self.assertEqual(parent["reference_endpoint_cdf_tolerance"], 0.001)
        self.assertEqual(p["marginal_undercoverage_alpha"], 0.01 / 164)
        for key, value in (("trials", 32), ("controls_per_component", 16), ("targets", [18, 19])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                require_plan({**p, key: value})

    def test_new_answers_match_reversed_convolution_and_analytic_moments(self):
        p = plan()
        for i in (18, 19):
            target = FamilyTarget(p["new_targets"][str(i)], p["family"])
            truths = target.exact()
            for b, truth in enumerate(truths):
                means = (target.means + target.shifts[b] * target.direction) @ target.contrasts.T
                expected_mean = np.average(means, axis=0, weights=target.probabilities)
                np.testing.assert_allclose(truth["mean"], expected_mean, atol=2e-15)
                for j in (0, 3, 7):
                    for label, probability in (("low", 0.025), ("high", 0.975)):
                        self.assertAlmostEqual(
                            target.cdf(truth[label][j], b, j, reverse=True), probability, places=9
                        )
            x = np.array([[0.0, 0.3, -0.4, 1.0]])
            f = target.integrand(truths)(x, target.logpdf(x))
            self.assertEqual(f.shape, (1, 99))
            self.assertEqual(f[0, 0], 1)
            self.assertNotEqual(f[0, 25], f[0, 0])

    def test_multi_mass_confidence_uses_own_denominators_and_keeps_whole_family(self):
        n, masses = 3, [1.0, 0.7, 1.4]
        expected, den, _, _, upper = expected_family(n, masses)
        raw = np.tile(expected, (64, 1))
        for j, denominator in enumerate(den):
            if denominator >= 0:
                raw[:, j] *= raw[:, denominator]
        wrong = raw[:, upper] - np.tile(np.repeat(masses, n), (64, 1)) * 0.05
        values = np.column_stack([raw, wrong])
        # Exact constants may have roundoff-sized interval radii, but own masses
        # must not become another block's target or be normalized away.
        result = assess(values, n, masses)
        self.assertTrue(result["precision_passed"])
        self.assertTrue(result["wrong_endpoints_rejected"])
        np.testing.assert_allclose(result["bounds"]["estimate"], expected, atol=1e-14)
        changed = values.copy()
        changed[:, 21] += 0.03 * masses[2]
        self.assertFalse(assess(changed, n, masses)["precision_passed"])
        with self.assertRaises(ValueError):
            assess(values[:, :-1], n, masses)

    def test_failures_remain_in_coverage_and_cannot_select_from_successes(self):
        p = plan()
        p["trials"] = 4
        good = dict(
            precision_passed=True,
            simultaneous_covered=True,
            marginal_covered=[True] * 7,
            wrong_endpoints_rejected=True,
            scaled_errors=[0.1] * 6,
        )
        records = [dict(status="complete", trial=j, assessment=good) for j in range(4)]
        records[-1] = dict(status="failed", trial=3, error="numerical failure")
        result = summarize(records, p, 7)
        self.assertEqual(result["joint_coverage"], 0.75)
        self.assertEqual(
            result["joint_undercoverage_pvalue"], binomtest(3, 4, 0.95, alternative="less").pvalue
        )
        self.assertTrue(result["mse_complete_only"])
        self.assertFalse(result["screen_passed"])
        summaries = {f"{a}/{i}": deepcopy(result) for a in p["arms"] for i in p["targets"]}
        self.assertFalse(decide(summaries, p)["progress_to_further_validation"])
        self.assertIsNone(decide(summaries, p)["combined_mse_ratio"])
        with self.assertRaises(ValueError):
            summarize(records[:-1], p, 7)

    def test_complete_small_engine_reconstructs_both_arms_and_rejects_corruption(self):
        p = plan()
        parent, _ = small_policy()
        target, initial, truths, masses, function = fixture(16, p, require_plan(p))
        results = {}
        for arm in p["arms"]:
            record = trial(target, initial, truths, masses, function, p, parent, 16, 8145, arm)
            self.assertEqual(record["status"], "complete", record.get("error"))
            validate_record(record, initial, truths, masses, p, parent, 16, arm, 8145)
            results[arm] = record
            for key in ("coarse", "assessment", "entropy"):
                wrong = deepcopy(record)
                if key == "coarse":
                    wrong[key][0][1] += 1
                elif key == "assessment":
                    wrong[key]["precision_passed"] = not wrong[key]["precision_passed"]
                else:
                    wrong[key][-1] += 1
                with self.subTest(arm=arm, key=key), self.assertRaises(ValueError):
                    validate_record(wrong, initial, truths, masses, p, parent, 16, arm, 8145)
        self.assertEqual(
            json_bytes(results["anchors"]["geometry"]),
            json_bytes(results["full_family"]["geometry"]),
        )
        self.assertEqual(results["anchors"]["work"], results["full_family"]["work"])
        self.assertEqual(
            results["anchors"]["fit"]["responses_sha256"],
            results["full_family"]["fit"]["responses_sha256"],
        )
