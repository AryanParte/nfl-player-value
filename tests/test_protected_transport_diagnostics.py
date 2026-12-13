"""Independent enumeration and complete-denominator checks for failure analysis."""

from copy import deepcopy
from itertools import product
import unittest

import numpy as np

from scripts.diagnose_protected_transport import allocation_floor, diagnose


def arm():
    return dict(
        mixture_masses=[0.1, 0.2, 0.3, 0.4],
        allocation=dict(counts=[16] * 4),
        diagnostic=dict(terms=[dict(residual=[v]) for v in [400, 9, 4, 1]]),
    )


class ProtectedTransportDiagnosticTests(unittest.TestCase):
    def test_observed_lower_bound_matches_independent_exhaustive_counts(self):
        a = arm()
        value = allocation_floor(a, 64, 8)
        scores = np.array([4, 0.36, 0.36, 0.16])
        choices = [v for v in product([8, 16, 32], repeat=4) if sum(v) == 64]
        expected = min(sum(scores / np.array(v)) for v in choices)
        self.assertAlmostEqual(value["posthoc_energy"], expected)
        self.assertAlmostEqual(value["frozen_energy"], sum(scores / 16))
        self.assertLess(value["posthoc_energy"], value["frozen_energy"])
        self.assertFalse(value["usable_for_estimation"])
        self.assertEqual(a, arm())

    def test_missing_trials_negative_variance_and_zero_denominators_are_explicit(self):
        a = arm()
        row = dict(status="complete", trial=0, arms=dict(baseline=a, candidate=deepcopy(a)))
        d = diagnose([row], 64, 8)
        self.assertAlmostEqual(d["candidate_floor_vs_baseline_floor"], 1)
        self.assertFalse(d["fresh_validation"])
        malformed = arm()
        malformed["allocation"]["counts"][0] = 16.5
        with self.assertRaises(ValueError):
            allocation_floor(malformed, 64, 8)
        self.assertFalse(
            diagnose([row, dict(status="unattempted")], 64, 8)[
                "complete_denominator_analysis_available"
            ]
        )
        for v in [-1, np.nan]:
            bad = arm()
            bad["diagnostic"]["terms"][0]["residual"][0] = v
            with self.assertRaises(ValueError):
                allocation_floor(bad, 64, 8)
        zero = arm()
        for term in zero["diagnostic"]["terms"]:
            term["residual"] = [0]
        self.assertEqual(allocation_floor(zero, 64, 8)["posthoc_energy"], 0)
        row["arms"]["baseline"] = zero
        self.assertIsNone(diagnose([row], 64, 8)["candidate_floor_vs_frozen_baseline"])


if __name__ == "__main__":
    unittest.main()
