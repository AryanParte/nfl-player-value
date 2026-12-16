"""Independent calculations for the paired training selector."""

from unittest import TestCase
from unittest.mock import patch
import numpy as np

from scripts import check_fitted_pair as checks, fitted_paired_loss as paired
from scripts import training_selection_study as parent
import test_triangular_transport as fixture


class PairedFittedTests(TestCase):
    def test_exact_tie_tail_prior_and_missing_blocks(self):
        v = dict(baseline=np.ones((8, 99)), candidate=np.full((10, 99), 0.5))
        self.assertEqual(paired.choose(v)["selected"], "candidate")
        v["candidate"][1, 91] += 99
        choice = paired.choose(v)
        self.assertEqual(choice["strictly_better"], [True, True, False])
        self.assertEqual(choice["prior_losses"]["candidate"], [165.0, 165.0, 264.0])
        self.assertEqual(choice["selected"], "baseline")
        v["candidate"][0, 0] = np.nan
        with self.assertRaises(ValueError):
            paired.choose(v)
        with self.assertRaises(ValueError):
            paired.choose({"baseline": v["baseline"]})

    def test_unequal_allocation_and_independent_net_shift(self):
        a = np.ones((8, 4, 99))
        b = a + 2
        counts = [32] * 7 + [64]
        masses = [0.125] * 8
        p = dict(nodes_per_replicate=sum(counts), allocation_minimum_nodes=32)
        loss = paired.weighted_losses([a, b], masses, counts, p)
        np.testing.assert_array_equal(loss[:, 0], 2 * np.square(masses) / counts)
        for m, c in (([1] * 8, counts), (masses, [32] * 8), (masses, [31, 33] + counts[2:])):
            with self.assertRaises(ValueError):
                paired.weighted_losses([a, b], m, c, p)

    def test_fitted_controls_density_and_duplicate_training_slots(self):
        _, rules, case = fixture.TriangularTransportTests().small()
        rules["nodes_per_replicate"] = 512
        _, _, original = parent.plans()
        plan = {**original, "base_seed": 2026121599, "diagnostic_nodes_per_component": 16}
        p = parent.fit.execution_plan(plan, rules, 8)
        train, _ = parent.fit.trial(case, plan, rules, 18, 0)
        self.assertEqual(train["status"], "complete", train.get("error"))
        checked = checks.compare(case, train, p, plan, dict(nodes=16, pairs=3))
        self.assertEqual(checked["charges"]["counts"]["shared"], 3 * 2 * 9 * 16)
        self.assertEqual(checked["charges"]["counts"]["direct"], 3 * 2 * 18 * 16)
        self.assertLess(checked["max_weighted_error"], 1e-8)
        models = parent.representations(train, case[1], p, plan)

        def duplicate(part, entropy, n):
            return np.tile(part[1], (n, 1))

        with (
            patch.object(paired, "draw_component", side_effect=duplicate),
            self.assertRaisesRegex(ValueError, "randomizations"),
        ):
            paired.responses(case[-1], models, train["training_reference"], [123], 16)
