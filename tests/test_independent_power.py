"""Check the discrete thresholds against exact integer tails, including off-by-one cases."""

from math import comb
import unittest

from scipy.stats import beta

from scripts.independent_power import BATCH, CASES, WIDTH, design, plan


class PowerTests(unittest.TestCase):
    def test_flag_boundary_from_exact_failure_counts(self):
        for n in (64, 768, 832, 896, 1024):
            row = plan(n)
            for key, count in (("joint", CASES), ("marginal", CASES * WIDTH)):
                k = row[key]["max_flagged_hits"]
                # At 95% coverage the probability of <= k successes is this
                # integer divided by 20**n. Sum the shorter, complementary tail.
                numerator = 20**n - sum(comb(n, j) * 19**j for j in range(k + 1, n + 1))
                self.assertLess(100 * count * numerator, 20**n)
                self.assertGreaterEqual(
                    100 * count * (numerator + comb(n, k + 1) * 19 ** (k + 1)), 20**n
                )
                self.assertAlmostEqual(row[key]["size"], numerator / 20**n)
                alternative = 10**n - sum(comb(n, j) * 9**j for j in range(k + 1, n + 1))
                self.assertAlmostEqual(row[key]["power"], alternative / 10**n)

    def test_floor_and_first_sufficient_batch(self):
        row = design()["selected"]
        self.assertIsNotNone(row)
        n, k = row["trials_per_case"], row["minimum_hits"]
        self.assertTrue(all(not plan(j)["sufficient"] for j in range(BATCH, n, BATCH)))
        self.assertEqual(row["requested"], 8 * n)
        self.assertGreaterEqual(beta.ppf(0.05, k, n - k + 1), 0.90)
        self.assertLess(beta.ppf(0.05, k - 1, n - k + 2), 0.90)
        self.assertFalse(plan(1)["sufficient"])
        with self.assertRaises(ValueError):
            plan(True)
