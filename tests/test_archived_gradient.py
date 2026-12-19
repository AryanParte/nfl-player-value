"""No archive access. Verify strict work accounting on a synthetic design."""

from copy import deepcopy
import unittest

import numpy as np

from scripts import check_archived_gradient as study


class ArchiveBudgetTests(unittest.TestCase):
    def test_counts_failures_and_timing_policy(self):
        d, y, contrasts, _ = study.known.fixture(np.random.default_rng(17), 37)
        result = study.evaluate(d, y, contrasts, *study.known.plans())
        self.assertTrue(result["complete_and_correct"])
        self.assertEqual(result["calls"], dict(fine=6, coarse=68))
        rows = deepcopy(result["rows"])
        for group in rows.values():
            for r in group:
                r.update(baseline=0.002, augmented=0.01, repeat=0.02)

        def summarize(calls=result["calls"]):
            return study.summarize(rows, calls, 1)

        self.assertTrue(summarize()["passed"])
        self.assertAlmostEqual(summarize()["projected_point_seconds"], 3200)
        self.assertFalse(summarize(dict(fine=7, coarse=68))["passed"])
        rows["fine"][0]["repeat"] = 5.0
        self.assertFalse(summarize()["passed"])
        rows["fine"][0]["repeat"] = 0.02
        rows["coarse"][1]["passed"] = False
        self.assertFalse(summarize()["passed"])
        rows["coarse"].pop()
        self.assertFalse(summarize()["passed"])
