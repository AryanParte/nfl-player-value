"""Closed-form variance answers protect failure diagnosis without new gate choices."""

import unittest

import numpy as np

from scripts.diagnose_archived_variance import diagnose_case, ratio_variance_parts


class ArchivedVarianceTests(unittest.TestCase):
    def inputs(self, sign=1):
        x = np.array([-1.0, 1.0, -1.0, 1.0])
        return np.column_stack((np.full(4, 2.0), -4 + x)), np.column_stack(
            (np.zeros(4), sign * x / 2)
        )

    def test_closed_form_signed_ratio_and_correlated_variance(self):
        out = ratio_variance_parts(*self.inputs(), 0, 1)
        self.assertEqual(out["ratio_estimate"], -2)
        self.assertAlmostEqual(out["variance_terms"]["coarse"], 1 / 12)
        self.assertAlmostEqual(out["variance_terms"]["correction"], 1 / 48)
        self.assertAlmostEqual(out["variance_terms"]["twice_covariance"], 1 / 12)
        self.assertAlmostEqual(out["delta_method_standard_error"], np.sqrt(3) / 4)
        self.assertAlmostEqual(sum(out["variance_fractions"].values()), 1)

    def test_negative_covariance_and_own_mass_scaling_are_preserved(self):
        a, b = self.inputs(-1)
        out = ratio_variance_parts(a, b, 0, 1)
        self.assertAlmostEqual(out["variance_terms"]["twice_covariance"], -1 / 12)
        self.assertAlmostEqual(out["delta_method_standard_error"], np.sqrt(1 / 48))
        self.assertAlmostEqual(out["variance_fractions"]["coarse"], 4)
        self.assertAlmostEqual(out["variance_fractions"]["twice_covariance"], -4)
        scaled = ratio_variance_parts(np.c_[a, 100 * a], np.c_[b, 100 * b], 2, 3)
        for key in (
            "ratio_estimate",
            "variance_terms",
            "variance_fractions",
            "delta_method_standard_error",
        ):
            self.assertEqual(out[key], scaled[key])
        self.assertEqual(scaled["own_mean_mass"], 200)

    def test_zero_variance_missing_mass_and_malformed_inputs(self):
        a = np.tile([2.0, -4.0], (4, 1))
        out = ratio_variance_parts(a, np.zeros_like(a), 0, 1)
        self.assertEqual(out["delta_method_standard_error"], 0)
        self.assertTrue(all(v is None for v in out["variance_fractions"].values()))
        for bad in (np.zeros_like(a), -a, np.full_like(a, np.nan)):
            with self.assertRaises(ValueError):
                ratio_variance_parts(bad, np.zeros_like(a), 0, 1)
        for args in ((a, a[:2], 0, 1), (a[:1], a[:1], 0, 1), (a, a, 0, 0), (a, a, True, 1)):
            with self.assertRaises(ValueError):
                ratio_variance_parts(*args)
        failed = dict(
            name="case", status="failed", numerical_valid=False, ranking_ready=False, error="budget"
        )
        self.assertIsNone(diagnose_case(failed)["decomposition"])

    def test_prior_order_uses_each_blocks_denominator(self):
        a, b = self.inputs()
        # One mean and two endpoint coordinates; deliberately unequal prior masses.
        block = np.c_[a, a[:, 1], a[:, 1]]
        correction = np.c_[b, b[:, 1], b[:, 1]]
        record = dict(
            name="case",
            status="complete",
            numerical_valid=False,
            ranking_ready=False,
            contrasts=1,
            shifts=[0.0, -1.0],
            contrast_labels=["first_unit/qb"],
            coarse=np.c_[block, 100 * block],
            correction=np.c_[correction, 100 * correction],
            plain_coarse=np.c_[block, 100 * block],
            diagnosis={
                str(s): {
                    k: dict(worst_contrast_index=0) for k in ("mean_sd", "lower_cdf", "upper_cdf")
                }
                for s in [-1.0, 0.0]
            },
        )
        out = diagnose_case(record)["decomposition"]
        self.assertEqual(list(out), ["0.0", "-1.0"])
        for quantity in ("mean_sd", "lower_cdf", "upper_cdf"):
            self.assertEqual(out["0.0"][quantity]["denominator"], 0)
            self.assertEqual(out["-1.0"][quantity]["denominator"], 4)
            self.assertEqual(out["-1.0"][quantity]["controlled"]["own_mean_mass"], 200)
            self.assertEqual(
                out["0.0"][quantity]["controlled"]["variance_terms"],
                out["-1.0"][quantity]["controlled"]["variance_terms"],
            )


if __name__ == "__main__":
    unittest.main()
