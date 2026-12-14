"""Independent finite-support checks before opening study outcomes."""

from copy import deepcopy
from itertools import product
import unittest

import numpy as np

from scripts.amortized_controls import variance_terms
from scripts.training_selection import choose, cost, losses


def example(scale=1.0):
    # Equal probability on each of two atoms within each stratum, unequal masses/counts.
    values = np.zeros((2, 2, 99))
    values[0, 1, [1, 26, 51]] = [2, 4, 8]
    values[1, 0, [75, 83, 91]] = [-6, 2, -4]
    terms = [variance_terms(x, x * (1 - scale)) for x in values]
    arm = dict(
        mixture_masses=[0.25, 0.75], allocation=dict(counts=[2, 4]), diagnostic=dict(terms=terms)
    )
    return arm, values * scale


class DensityChoiceTests(unittest.TestCase):
    def test_trace_matches_all_possible_independent_stratified_draws(self):
        arm, values = example(0.25)
        estimates = []
        for sample in product(range(2), repeat=6):
            estimates.append(
                0.25 * values[0, list(sample[:2])].mean(axis=0)
                + 0.75 * values[1, list(sample[2:])].mean(axis=0)
            )
        var = np.var(estimates, axis=0)
        expected = [var[a] + var[b] for a, b in ((1, 75), (26, 83), (51, 91))]
        np.testing.assert_allclose(losses(arm, budget=6, minimum=2), expected, rtol=1e-14)

    def test_signed_expectation_under_either_choice_and_independent_correction(self):
        # Finite densities on two atoms. Control numerator sums to zero.
        for scale in (0.5, 1.0, 2.0):
            decision = choose(
                dict(baseline=example()[0], candidate=example(scale)[0]), budget=6, minimum=2
            )
            blend = decision["selected"] == "candidate"
            self.assertEqual(blend, scale < 1)
            q0 = np.array([0.25, 0.75])
            q = np.array([0.5, 0.5]) if blend else q0
            control = np.array([2.0, -2.0]) / q
            coarse = np.array([-4.0, 1.0]) / q - control
            correction = np.array([-2.0, 0.5]) / q0
            answer = sum(
                q[i] * q0[j] * (coarse[i] + correction[j]) for i, j in product(range(2), repeat=2)
            )
            self.assertAlmostEqual(answer, -4.5)

    def test_one_prior_can_veto_and_damage_cannot_become_a_fallback(self):
        arms = dict(baseline=example()[0], candidate=example(0.01)[0])
        t = arms["candidate"]["diagnostic"]["terms"][0]
        t["baseline"][91] = t["residual"][91] = 1000.0
        self.assertEqual(choose(arms, budget=6, minimum=2)["strictly_better"], [True, True, False])
        self.assertEqual(choose(arms, budget=6, minimum=2)["selected"], "baseline")
        for change in ("missing", "count", "shape", "nonfinite", "negative"):
            bad = deepcopy(arms)
            arm = bad["candidate"]
            values = arm["diagnostic"]["terms"][0]["residual"]
            if change == "missing":
                del bad["baseline"]
            elif change == "count":
                arm["allocation"]["counts"] = [2, 2]
            elif change == "shape":
                values.pop()
            else:
                values[-1] = np.nan if change == "nonfinite" else -1.0
            with self.subTest(change=change), self.assertRaises(ValueError):
                choose(bad, budget=6, minimum=2)

    def test_budget_boundary_charges_both_fits_and_all_splits(self):
        plan = dict(
            training_nodes=2048,
            allocation_replicates=8,
            allocation_component_nodes=32,
            replicates=64,
            nodes_per_replicate=2048,
            correction_nodes_per_replicate=32,
        )
        settings = dict(selection_nodes=128, evaluation_nodes=1024)
        self.assertEqual(
            cost(13824, plan, settings),
            dict(
                training=24832,
                selection=2304,
                integration=135168,
                standalone=160000,
                evaluation=18432,
                verification=20736,
                total=199168,
            ),
        )
        self.assertGreater(cost(13825, plan, settings)["standalone"], 160000)
