"""Limits, signed controls and independent observation-space derivatives."""

import unittest
from unittest.mock import patch

import numpy as np

from nfl_value.conditional_archive import SquareRootTarget
from nfl_value.variance_mixture import system
from scripts import check_posterior_gradient as study
from scripts.posterior_gradient import GradientCell, affine_controls


def target(design, groups):
    return SquareRootTarget(
        design,
        np.arange(design.x.shape[0]),
        groups,
        *study.plans(),
        evaluation_limit=1,
        deadline=np.inf,
    )


class GradientTests(unittest.TestCase):
    def test_full_alias_and_unobserved_player_cancel_without_games(self):
        design = system(
            np.column_stack((np.ones((8, 2)), np.zeros(8))),
            ["context/intercept", "qb/starter", "qb/missing"],
            1,
        )
        model = target(design, ["qb"])
        query = GradientCell(model, [[0, 1, -1]], [0, -1, 1])
        with patch.object(model.solver, "cell", wraps=model.solver.cell) as cell:
            fit, g, scores = query.evaluate([np.log(0.25)])
            self.assertEqual(cell.call_count, 1)
        np.testing.assert_allclose(g, 0, atol=1e-13)
        np.testing.assert_allclose(scores[:, 0], (query.centers[:, 0] - np.log(0.25)) / 9)
        np.testing.assert_allclose(fit["diagonal"], [8])
        self.assertEqual(fit["location"].shape, (1, 1))

    def test_single_game_is_confounded_with_flat_intercept(self):
        design = system(np.ones((8, 1)), ["context/intercept"], 1, ["a"] * 8)
        model = target(design, ["game"])
        fit, g, _ = GradientCell(model, [[1]], [0]).evaluate([np.log(2)])
        self.assertAlmostEqual(fit["diagonal"][0], 1 / 8 + 1 / 2)
        np.testing.assert_allclose(g, 0, atol=1e-13)
        # Conditioning on a fixed intercept would spuriously learn precision.
        omitted = (1 - 2 / (8 + 2)) / 2
        self.assertAlmostEqual(omitted - g[0], 0.4)

    def test_gaussian_identity_and_boundary_violations(self):
        out = study.gaussian()
        self.assertTrue(out["passed"])
        self.assertEqual(out["boundary_flux"], 1)
        self.assertGreater(out["unsafe_quadratic_growth"], 0)
        weighted = affine_controls([[1.0], [2.0]], [[2.0], [-4.0]], [0.0, 3.0], [1.0])
        np.testing.assert_array_equal(weighted, [[0, 0], [-12, -9]])

    def test_all_frozen_synthetic_derivatives(self):
        report = study.check()
        self.assertEqual(len(report["checks"]), 96)
        self.assertTrue(report["passed"], [v for v in report["checks"] if not v["passed"]][:2])

    def test_invalid_queries_are_rejected_before_use(self):
        design = system(np.ones((8, 2)), ["context/intercept", "qb/a"], 1)
        t = target(design, ["qb"])
        for bad in ([], [0, 0], [np.nan]):
            with self.assertRaises(ValueError):
                GradientCell(t, [[0, 1]], bad)
        with self.assertRaises(ValueError):
            GradientCell(t, [[1]], [0])
        with self.assertRaises(ValueError):
            GradientCell(t, [[0, 1]], [0]).evaluate([np.inf])
        self.assertEqual(t.evaluations, 0)
        for weight in ([-1], [np.nan], [0, 1]):
            with self.assertRaises(ValueError):
                affine_controls([[1]], [[1]], weight, [0])
