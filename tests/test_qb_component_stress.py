"""Local alternatives with signed and shared benchmark reversals."""

import unittest

import numpy as np

from scripts.qb_component_stress import diagnose, evaluate, local_steps
from test_qb_allocation import fixture


class LocalChanges(unittest.TestCase):
    def test_single_group_cost_includes_the_benchmark_and_unequal_volume(self):
        data = fixture()
        offsets, own = local_steps(*data)
        # Both QBs have the same component and workload, and D has
        # no snaps, yet changes first-unit comparisons through the weights.
        np.testing.assert_array_equal(own[0], own[1])
        self.assertEqual(own.shape, (3, 3))
        np.testing.assert_allclose(offsets[0], offsets[1])
        cold = ~own.any(axis=0)
        self.assertTrue(np.all(offsets[:3, cold] < 0))
        np.testing.assert_allclose(3 * offsets[0, cold], 2 * offsets[2, cold])
        np.testing.assert_allclose(offsets[3:, cold], 0)
        result = evaluate(*data)
        for case in result.values():
            self.assertEqual(case["pairs"]["targets"], 3)
            self.assertLessEqual(case["pairs"]["any_local"], case["pairs"]["targeted"])

    def test_reversals_overlap_and_simultaneous_counts_use_actual_scenarios(self):
        result = diagnose(
            np.array([1.0, -1.0, 2.0, 0.0]),
            np.array([3.0, 4.0, 3.0, 1.0]),
            np.array([[-2.0, 2.0], [2.0, 0.0], [1.0, -2.0], [0.0, 1.0]]),
            np.array([[True, False]] * 4),
        )
        self.assertEqual(result["targeted"], 3)
        self.assertEqual(result["any_local"], 2)
        self.assertEqual(result["via_own_group"], 2)
        self.assertEqual(result["via_other_group"], 1)
        self.assertEqual(result["via_both"], 1)
        self.assertEqual(result["distributed_only"], 1)
        self.assertEqual(result["baseline_ties"], 1)
        self.assertEqual(result["scenario_ties"], 3)
        self.assertEqual(result["simultaneous"], [0, 0.5, 0.75, 2])

    def test_reject_wrong_order_and_impossible_local_changes(self):
        d, matrix, counts, graph, fit, cells = fixture()
        with self.assertRaisesRegex(ValueError, "opportunity"):
            local_steps(d, matrix, counts[::-1], graph, fit, cells)
        with self.assertRaisesRegex(ValueError, "targeted"):
            diagnose(np.array([1.0]), np.array([2.0]), np.array([[3.0]]), np.array([[True]]))
