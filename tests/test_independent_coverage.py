"""Truth inversion is separate from precision and has to include each prior's own mass."""

from unittest import TestCase

import numpy as np

from scripts.independent_coverage import invert, parent


class CoverageTests(TestCase):
    def fixture(self):
        masses = [1.0, 2.0, 0.5]
        expected, den, *_ = parent.family_study.expected_family(8, masses)
        rng = np.random.default_rng(1812)
        residuals = rng.normal(size=(64, 75)) * 0.00001
        residuals -= residuals.mean(0)
        x = np.tile(expected, (64, 1)) + residuals
        for k, j in enumerate(den):
            if j >= 0:
                x[:, k] *= x[:, j]
        x[:, 0] += 0.0001
        x[:, 51] += 0.0001
        y = np.column_stack((x, np.ones((64, 24))))
        # The first two terms exceed the final variance when negatively correlated.
        correction = -0.25 * (y - y.mean(0))
        return y - correction, correction, masses, parent.family_study.assess(y, 8, masses)

    def test_inversion_matches_fieller_and_preserves_signed_covariance(self):
        report = invert(*self.fixture())
        missed = {x["coordinate"]: x for x in report["misses"]}
        self.assertEqual(missed[0]["kind"], "mass")
        self.assertEqual(missed[51]["prior"], 2)
        self.assertEqual(missed[51]["kind"], "mean")
        self.assertLess(missed[51]["shares"]["twice_covariance"], 0)
        self.assertAlmostEqual(sum(missed[51]["shares"].values()), 1)
        self.assertGreater(missed[51]["statistic"], report["critical"])

    def test_constant_nonzero_error_has_no_finite_statistic(self):
        y, fine, masses, _ = self.fixture()
        y[:, 1] = 1 / 128
        fine[:, 1] = 0
        assessment = parent.family_study.assess(y + fine, 8, masses)
        data = invert(y, fine, masses, assessment)
        miss = next(v for v in data["misses"] if v["coordinate"] == 1)
        self.assertTrue(miss["zero_error_bar"])
        self.assertIsNone(miss["statistic"])
        self.assertIsNone(miss["shares"])

    def test_marginal_and_joint_labels_are_both_checked(self):
        for key in ("covered", "marginal_covered"):
            args = self.fixture()
            args[-1][key][0] = True
            with self.assertRaisesRegex(ValueError, "inversion"):
                invert(*args)
