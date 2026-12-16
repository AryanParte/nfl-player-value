"""Analytical Fieller failure classification with non-unit prior masses."""

import unittest

import numpy as np

from scripts.analyze_training_selection import decompose, diagnosis, split_coarse
from scripts.family_study import assess


class AnalysisTests(unittest.TestCase):
    def test_interval_failure_point_failure_and_negative_covariance_are_distinct(self):
        masses = [1.0, 0.7, 1.4]
        # Each prior has its own mass. Alternate signs change only the third lower CDF block.
        coarse = np.tile(
            np.r_[
                np.concatenate(
                    [
                        np.r_[m, np.zeros(8), np.full(8, m * 0.025), np.full(8, m * 0.975)]
                        for m in masses
                    ]
                ),
                np.zeros(24),
            ],
            (64, 1),
        )
        correction = np.zeros_like(coarse)
        coarse[:, 26] = 0.7 * 0.02
        coarse[:, 59] += 1.4 * 0.02 * np.tile([-1.0, 1.0], 32)
        correction[:, 59] = -1.4 * 0.01 * np.tile([-1.0, 1.0], 32)
        saved = assess(coarse + correction, 8, masses)
        result = decompose(coarse, correction, saved, masses)
        # Physical and mapped terms have opposite signs and unequal masses.
        weights = [0.0625] * 8 + [0.25, 0.25]
        strata = np.zeros((64, 10, 99))
        strata[:, 0, :] = 32 * coarse
        strata[:, 9, :] = -4 * coarse
        split_coarse(dict(coarse=strata), weights, coarse, correction, result)
        summary = diagnosis(
            [
                dict(
                    status="complete",
                    diagnosis=result,
                    selected="candidate",
                    maximum_tolerance_ratio=saved["maximum_tolerance_ratio"],
                ),
                dict(status="failed", trial=1, error="fit"),
            ]
        )
        self.assertEqual(summary["analyzed"], 1)
        self.assertEqual(summary["requested"], 2)
        self.assertEqual(summary["point_alone_exceeds"], 1)
        self.assertEqual(summary["allowance_alone_exceeds"], 1)
        self.assertEqual(summary["failures_by_quantity"], dict(mean_sd=1, lower_cdf=1))
        self.assertEqual(summary["failures_by_prior"], {"1": 1, "2": 1})
        # (2Z - Z)^2 splits into 4 + 1 - 4.
        for name, expected in zip(("coarse", "correction", "twice_covariance"), (4, 1, -4)):
            self.assertAlmostEqual(summary["variance_shares"][name], expected)
        self.assertAlmostEqual(
            summary["coarse_partition"]["blend_mapped"], -summary["variance_terms"]["coarse"]
        )
        self.assertAlmostEqual(
            summary["coarse_partition"]["blend_physical"], 2 * summary["variance_terms"]["coarse"]
        )
        strata[0, 0, 1] += 1
        with self.assertRaises(ValueError):
            split_coarse(dict(coarse=strata), weights, coarse, correction, result)
        saved["precision_passed"] = True
        with self.assertRaises(ValueError):
            decompose(coarse, correction, saved, masses)
