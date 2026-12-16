import unittest

import numpy as np

from scripts.review_paired_proxy import ranks, tail


class ProxyReviewTests(unittest.TestCase):
    def test_order_ties_and_constant_vector(self):
        a = np.array([3.0, 1.0, 2.0, 1.0])
        b = np.array([3.0, 3.0, 2.0, 0.0])
        first, second, summary = ranks(a, b)
        np.testing.assert_array_equal(first, [1, 3.5, 2, 3.5])
        np.testing.assert_array_equal(second, [1.5, 1.5, 3, 4])
        self.assertEqual(summary["largest_proxy_rank"], 3.5)
        self.assertIsNone(ranks(a, a * 0)[2]["spearman"])
        self.assertAlmostEqual(ranks(a, 4 - a)[2]["spearman"], -1)
        with self.assertRaises(ValueError):
            ranks(a, -a)

    def test_mirror_tails_have_same_variance_and_covariance_with_mass(self):
        m = np.array([1.0, 2.0, 3.0, 4.0])
        s = np.array([0.1, 0.24, 0.25, 0.29])
        draws = np.column_stack([m, s, m - s])
        correction = np.tile([0.2, 0.02, 0.18], (4, 1))
        ratio = (s.mean() + 0.02) / (m.mean() + 0.2)
        expected = np.var(s - ratio * m, ddof=1) / len(m) / ((m.mean() + 0.2) * 0.001) ** 2
        position = dict(denominator=0, scaled_variance=dict(coarse=expected))
        lower = tail(draws, correction, dict(**position, coordinate=1, quantity="lower_cdf"))
        upper = tail(draws, correction, dict(**position, coordinate=2, quantity="upper_cdf"))
        for term in lower:
            self.assertAlmostEqual(lower[term], upper[term])
        self.assertLess(lower["minus_twice_covariance"], 0)
        self.assertAlmostEqual(sum(upper.values()), expected)
        position["scaled_variance"]["coarse"] = 0.0
        with self.assertRaises(ValueError):
            tail(draws, correction, dict(**position, coordinate=1, quantity="lower_cdf"))
