"""Prior reversals and unequal slot weights in the paired screen."""

import unittest
import numpy as np
from scripts.analyze_paired_selection import compare, held_out_weights


class ReversalTests(unittest.TestCase):
    def test_total_loss_and_three_prior_dominance_are_distinct(self):
        losses = dict(baseline=np.ones((8, 99)), candidate=np.full((10, 99), 0.5))
        second = {k: v.copy() for k, v in losses.items()}
        second["candidate"][3, 98] += 100
        d = compare(losses, second)
        self.assertTrue(d["lost_dominance"])
        self.assertEqual(d["excess_total"], 0)
        self.assertEqual(d["largest_movement"]["slot"], 3)
        self.assertGreater(d["holdout_ratios"][2], 1)
        second["candidate"][3, 98] += 200
        self.assertEqual(compare(losses, second)["excess_total"], 3)
        # Reversing inputs leaves the physical fallback above the smaller holdout loss.
        back = compare(second, losses)
        self.assertEqual(back["selected"], "baseline")
        self.assertEqual(back["excess_total"], 297)
        self.assertEqual(back["largest_movement"]["change"], -300)

    def test_duplicate_slots_still_receive_separate_weights(self):
        terms = [
            dict(
                baseline=[1.0] * 99,
                adjustment=[0.0] * 99,
                residual=[1.0] * 99,
                minus_twice_covariance=[0.0] * 99,
            )
        ] * 8
        arm = dict(
            mixture_masses=[0.125] * 8,
            allocation=dict(counts=[32] * 7 + [64]),
            diagnostic=dict(terms=terms),
        )
        v = held_out_weights(arm, dict(nodes_per_replicate=288, allocation_minimum_nodes=32))
        np.testing.assert_array_equal(v[3], 2 * v[7])
