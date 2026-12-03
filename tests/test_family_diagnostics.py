"""Descriptions retain block normalizers, negative covariance and original gates."""

import unittest

from scripts.analyze_family_controls import average_variance, coordinate, precision_reasons
from scripts.family_study import expected_family


class FamilyDiagnosticTests(unittest.TestCase):
    def test_precision_diagnosis_separates_error_and_uncertain_failure(self):
        expected, _, _, _, _ = expected_family(2, [1, 0.7])
        bounds = {k: expected.copy() for k in ("estimate", "low", "high")}
        bounds["low"][13] -= 0.0001
        bounds["high"][13] += 0.0012
        uncertainty = precision_reasons(dict(bounds=bounds), 2, [1, 0.7])
        self.assertEqual(uncertainty["failed_coordinates"][0]["coordinate"], 13)
        self.assertEqual(uncertainty["failed_coordinates"][0]["prior_block"], 1)
        self.assertFalse(uncertainty["any_point_outside"])
        self.assertFalse(uncertainty["any_interval_wholly_outside"])
        # The frozen rule adds point discrepancy to the larger one-sided radius;
        # inspecting only the two endpoints would weaken asymmetric Fieller checks.
        bounds["estimate"][13] = expected[13] + 0.0004
        bounds["low"][13] = expected[13] - 0.0005
        bounds["high"][13] = expected[13] + 0.0005
        skew = precision_reasons(dict(bounds=bounds), 2, [1, 0.7])
        self.assertEqual(len(skew["failed_coordinates"]), 1)
        bounds["estimate"][8] = 0.02
        bounds["low"][8], bounds["high"][8] = 0.015, 0.025
        error = precision_reasons(dict(bounds=bounds), 2, [1, 0.7])
        self.assertEqual(len(error["failed_coordinates"]), 2)
        self.assertTrue(error["any_point_outside"])
        self.assertTrue(error["any_interval_wholly_outside"])
        bounds["low"][8] = 1
        with self.assertRaisesRegex(ValueError, "reversed"):
            precision_reasons(dict(bounds=bounds), 2, [1, 0.7])

    def test_later_prior_coordinate_uses_its_own_mass(self):
        self.assertEqual(
            coordinate(2, [1, 0.7, 1.4], 14),
            dict(coordinate=17, denominator=14, prior_block=2, quantity="lower_cdf", contrast=0),
        )
        self.assertEqual(coordinate(2, [1, 0.7, 1.4], 17)["quantity"], "upper_cdf")
        with self.assertRaises(ValueError):
            coordinate(2, [1, 0.7, 1.4], 18)

    def test_negative_covariance_and_undefined_zero_variance_are_preserved(self):
        rows = [
            dict(
                variance_terms=dict(coarse=4.0, correction=1.0, twice_covariance=-2.0),
                delta_method_standard_error=3**0.5,
            )
        ] * 3
        result = average_variance(rows)
        self.assertAlmostEqual(result["fractions"]["twice_covariance"], -2 / 3)
        self.assertGreater(result["fractions"]["coarse"], 1)
        self.assertIsNone(average_variance([]))
        zero = average_variance(
            [
                dict(
                    variance_terms=dict(coarse=0.0, correction=0.0, twice_covariance=0.0),
                    delta_method_standard_error=0.0,
                )
            ]
        )
        self.assertEqual(
            zero["fractions"], dict(coarse=None, correction=None, twice_covariance=None)
        )
        with self.assertRaises(ValueError):
            average_variance(
                [
                    dict(
                        variance_terms=dict(coarse=1.0, correction=1.0, twice_covariance=0.0),
                        delta_method_standard_error=5.0,
                    )
                ]
            )
