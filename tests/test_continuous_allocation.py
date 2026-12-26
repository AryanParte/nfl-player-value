"""Fresh analytical controls for prior allocation moments, independent of NFL EPA."""

from math import exp, log, pi, sqrt
import unittest
from unittest.mock import patch

import numpy as np
from scipy.special import roots_hermitenorm

from scripts.continuous_allocation import AllocationBasis
from scripts.continuous_allocation_check import evaluate, rotation, tilt, direct
from scripts.qb_components import Incidence


class ContinuousAllocationTests(unittest.TestCase):
    def test_observed_and_cold_coupling_scale_changes_and_extremes(self):
        h = np.array([[1, -1], [1, 0], [0, 1], [0, 0]], dtype=float)
        basis = AllocationBasis.build([[2, 1], [1, 2]], [2, 0], h)
        q = np.array([-50.0, 0, 2, 50.0])
        o = -q
        b = np.array([1.0, 3.0, 7.0, 5.0])
        mean, second = basis.moments(q, o, 2, b)
        warm, cold = h.T
        # Complete the square directly in two component coordinates.
        v = (cold**2 / 2)[:, None] * np.exp(-q) + (warm - cold / 2)[:, None] ** 2 / (
            1.5 * np.exp(q) + 2 * np.exp(o)
        )
        np.testing.assert_allclose(mean, np.sqrt(v * b * pi) / 2, rtol=1e-12, atol=0)
        np.testing.assert_allclose(second, b * v, rtol=1e-12, atol=0)
        order = [1, 0]
        swapped = AllocationBasis.build([[2, 1], [1, 2]], [0, 2], h[:, order])
        np.testing.assert_allclose(swapped.moments(q, o, 2, b), (mean, second), rtol=1e-12, atol=0)

    def test_shared_random_precision_has_closed_form_for_both_moments(self):
        # All random effects share a shift G ~ N(0, 1.7²), so
        # v(G) = v(0) exp(-G). This law differs from the archive check.
        basis = AllocationBasis.build([[2, 0], [0, 3]], [1, 2], [[2, -1], [0, 0]])
        z, w = roots_hermitenorm(64)
        g = 1.7 * z
        mean, second = basis.moments(g + log(4), g + log(9), 3, np.full(len(g), 4.5))
        v = 4 / (2 * 4 + 9) + 1 / (3 * 4 + 2 * 9)
        expected = [sqrt(4.5 * v * pi) * 3 / 8 * exp(1.7**2 / 8), 4.5 * v / 2 * exp(1.7**2 / 2)]
        np.testing.assert_allclose(
            (mean @ w, second @ w),
            np.column_stack([expected, [0.0, 0.0]]) * sqrt(2 * pi),
            rtol=1e-12,
            atol=0,
        )

    def test_independent_law_cold_only_is_exact_and_zero_targets_remain_zero(self):
        graph = Incidence(np.array([[2.0]]), np.array([0]), np.array([[2.0], [0.0]]), 1, 0)
        pairs = (np.array([0]), np.array([1]))
        upper = direct(graph, pairs, 0)
        basis = AllocationBasis.build([[2]], [0], [[2], [0], [2]])
        for shift in (-log(4), 0, log(4)):
            p = np.array([0.5, 1.0])
            factor = np.exp(-p * (log(400) + shift) + p * p * 4.5)
            ex = factor * np.array([sqrt(9 * pi) * 3 / 8, 4.5])
            expected = np.column_stack([ex, [0.0, 0.0], ex])
            np.testing.assert_allclose(rotation(basis, shift, 20), expected, atol=0, rtol=1e-10)
            normalized, _ = tilt(graph, pairs, shift, upper)
            np.testing.assert_allclose(normalized, [[1, 0, 1], [1, 0, 1]], atol=0, rtol=1e-10)

    def test_pair_differences_keep_joint_workload_and_zero_loadings(self):
        # Identical rows in one comparison, unequal workloads in another.
        graph = Incidence(
            np.array([[1.0, -0.25], [-0.25, 1.0]]),
            np.ones(2),
            np.array([[1, -1], [1, -1], [1, -1], [2, -2], [0, 0], [-2, 2]]),
            2,
            0,
        )
        result = evaluate(graph, 2, {"qb_prior_mean_shifts": [-log(4), log(4)]}, [4, 400])
        self.assertEqual(result["targets"], 9)
        for row in result["priors"]:
            blocks = row["summaries"]
            self.assertEqual(blocks["first_unit"]["pairs"]["nonzero"], 0)
            self.assertIsNone(blocks["first_unit"]["pairs"]["rms_over_mean"])
            self.assertEqual(blocks["equal_player"]["pairs"]["nonzero"], 1)
            self.assertEqual(blocks["opportunity_weighted"]["signed"]["nonzero"], 1)
        with patch(
            "scripts.continuous_allocation_check.rotation",
            side_effect=lambda *args: rotation(*args) * 1.0001,
        ):
            with self.assertRaisesRegex(ValueError, "integral check"):
                evaluate(graph, 2, {"qb_prior_mean_shifts": []}, [4])

    def test_invalid_nodes_and_indefinite_costs_fail_closed(self):
        with self.assertRaises(ValueError):
            AllocationBasis.build([[1, 2], [2, 1]], [1, 1], [[1, 2]])
        with self.assertRaises(ValueError):
            AllocationBasis.build([[1]], [-1], [[1]])
        basis = AllocationBasis.build([[1]], [2], [[1]])
        for args in (
            ([0, 1], [0], 3, [1]),
            ([np.inf], [0], 3, [1]),
            ([0], [0], 1, [1]),
            ([0], [0], 3, [np.nan]),
            ([900], [900], 3, [1]),
        ):
            with self.assertRaises(ValueError):
                basis.moments(*args)
