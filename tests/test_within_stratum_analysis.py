"""Rebuild the declared diagnostics without conflating precision and coverage."""

import json
import unittest

import numpy as np

from nfl_value.component_allocation import weighted_total, pilot_allocation
from scripts.analyze_within_stratum import loss_breakdown, verify_trial, SPLITS
from scripts import within_stratum_study as study


class WithinAnalysisTests(unittest.TestCase):
    def test_variance_pooling_keeps_signed_covariance_and_counts(self):
        draws = np.array([[-1.0, 1.0], [1.0, -1.0]])
        x = study.paired_terms(draws, draws / 2)
        y = study.paired_terms(draws * 2, -draws * 3)
        records = [dict.fromkeys(SPLITS, k) for k in (x, y)]
        result = loss_breakdown(records, [1])["holdout"]
        self.assertEqual(result["improved"], 1)
        self.assertEqual(result["ratio"], 9.25 / 5)
        self.assertEqual(result["removed_variance_over_base"], 25.25 / 5)
        self.assertEqual(result["minus_twice_covariance_over_base"], -21 / 5)
        x["within"][1] = 1
        with self.assertRaises(ValueError):
            loss_breakdown(records, [1])

    def test_missed_interval_and_corrupted_pilot(self):
        _, _, p, family = study.plans()
        masses = family["masses"]
        weights = [0.125] * 8
        truth = np.concatenate(
            [np.r_[m, np.zeros(8), np.full(8, 0.025 * m), np.full(8, 0.975 * m)] for m in masses]
            + [np.zeros(24)]
        )
        plain = np.tile(truth, (8, 8, 1))
        coarse = np.tile(truth, (64, 8, 1))
        coarse[:, :, 67] += 0.002 * masses[2]
        total = weighted_total(coarse, weights)
        projected = total @ study.parent.ratio_transform(truth, 8, 3)
        row = dict(
            mixture_masses=weights,
            pilot_plain=plain,
            pilot_controlled=plain,
            allocation=pilot_allocation(plain, plain, weights, p),
            standalone=140000,
            calls=148192,
            charges={"total": 148192},
            correction=np.zeros_like(coarse),
            coarse=dict.fromkeys(study.ARMS, coarse),
            reference=truth,
            scrambles=study.paired_terms(projected, projected),
            assessment=dict.fromkeys(
                study.ARMS, study.parent.family_study.assess(total, 8, masses)
            ),
        )
        issues = json.loads(json.dumps(verify_trial(row, p, masses), allow_nan=False))
        failed = issues["within"]["precision"][0]
        self.assertEqual(failed["coordinate"], 67)
        self.assertEqual(failed["denominator"], 50)
        self.assertAlmostEqual(failed["point_error"], 2)
        self.assertIn(67, issues["within"]["missed"])
        row["allocation"]["counts"][0] *= 2
        with self.assertRaisesRegex(ValueError, "pilot"):
            verify_trial(row, p, masses)
