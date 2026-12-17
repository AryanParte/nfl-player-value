"""Projection normalization and inclusive failed denominators."""

import unittest
from unittest.mock import Mock

import numpy as np

from scripts.analyze_gradient_study import gaussian_margin, label, coordinates

from nfl_value.ingestion import json_bytes
from scripts.analyze_gradient_study import failures, loss, SPLITS


class GradientAnalysisTests(unittest.TestCase):
    def test_all_prior_layouts_and_displaced_controls(self):
        for b in range(3):
            self.assertEqual(label(25 * b), (b, "mass", None))
            for j in range(8):
                self.assertEqual(label(25 * b + 1 + j), (b, "mean", j))
                self.assertEqual(label(25 * b + 9 + j), (b, "lower", j))
                self.assertEqual(label(25 * b + 17 + j), (b, "upper", j))
                self.assertEqual(label(75 + 8 * b + j), (b, "displaced", j))
        with self.assertRaises(ValueError):
            label(99)

    def test_positive_over_zero_is_a_failure_even_if_total_improves(self):
        values = dict(pooled=[1.0] * 98 + [0.0], within=[0.5] * 99)
        records = [dict.fromkeys(SPLITS, values)] * 8
        summary = dict(positive_over_zero=[98], worst=None, energy=49.5 / 98)
        review = coordinates(records, summary, 1.1)
        self.assertEqual(review["also_exceeding"], 1)
        self.assertEqual(review["violations"][0]["coordinate"], 98)
        self.assertIsNone(review["violations"][0]["holdout"])
        with self.assertRaises(ValueError):
            coordinates(records, dict(summary, worst=0.5), 1.1)

    def test_defensive_gaussian_slots_and_strict_decay(self):
        proposal = Mock(prior_mean=np.ones(4))
        parts = [(0.15, np.zeros(4), np.eye(4), None)] * 8
        parts[3] = parts[7] = (0.05, np.ones(4), 9 * np.eye(4), None)
        proposal.components.return_value = parts
        self.assertAlmostEqual(gaussian_margin(proposal, 9), 1 / 18)
        with self.assertRaises(ValueError):
            gaussian_margin(proposal, 18)
        for alternate in (
            (0.01, np.ones(4), 9 * np.eye(4), None),
            (0.05, np.ones(4), 9 * np.eye(4), 5),
            (0.05, np.ones(4), np.eye(4), None),
        ):
            parts[7] = alternate
            with self.assertRaises(ValueError):
                gaussian_margin(proposal, 9)

    def test_normalize_both_projections_to_baseline_before_pooling(self):
        records = []
        for a, b in ((1, 2), (3, 1)):
            row = {
                k: dict(pooled=[a], within=[b], adjustment=[1], minus_twice_covariance=[b - a - 1])
                for k in SPLITS
            }
            row["projections"] = dict(
                physical=dict(remaining=[0.5 * a]), gradient=dict(remaining=[0.25 * a])
            )
            records.append(row)
        result = loss(records, [0])
        self.assertEqual(result["holdout"]["ratio"], 0.75)
        self.assertEqual(result["scrambles"]["improved"], 1)
        self.assertEqual(result["projected_fraction"], dict(physical=0.5, gradient=0.25))
        records[1]["training"]["adjustment"] = [0.0]
        with self.assertRaises(ValueError):
            loss(records, [0])

    def test_marginal_miss_and_interval_width_are_independent(self):
        f = dict(
            quantity="upper_cdf",
            coordinate=19,
            point_error=0.6,
            allowance=0.55,
            scaled_variance=dict(coarse=1.0, correction=0.01, twice_covariance=-0.05),
        )
        trial = dict(failed=[f], missed=[])
        diagnostics = failures({"1/2": trial, "1/3": dict(failed=[], missed=[50])})
        self.assertEqual(diagnostics["missed"], {"1/3": [50]})
        self.assertEqual(diagnostics["coordinates"], {"1/2": [19]})
        self.assertEqual(diagnostics["point_only_outside"], 0)
        self.assertEqual(diagnostics["allowance_only_outside"], 0)
        self.assertEqual(diagnostics["variance_sum"]["twice_covariance"], -0.05)
        self.assertIsNone(failures({})["max_point_error"])
        json_bytes(diagnostics)
