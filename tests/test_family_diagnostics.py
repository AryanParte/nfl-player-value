"""Descriptions retain block normalizers, negative covariance and original gates."""

import unittest

from scripts.analyze_family_controls import average_variance, coordinate


class FamilyDiagnosticTests(unittest.TestCase):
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
