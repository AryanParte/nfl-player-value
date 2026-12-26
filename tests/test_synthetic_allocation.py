"""Offline conditional and cumulative checks on synthetic QB groups."""

import unittest
from unittest.mock import patch

import numpy as np

from scripts import synthetic_allocation as study


class SyntheticSeasonTests(unittest.TestCase):
    def test_frozen_posterior_against_both_references(self):
        result = study.run()
        self.assertFalse(result["ranking_ready"])
        self.assertEqual(len(result["cases"]), 3)
        self.assertLess(result["max_scaled_dense_error"], 1e-8)
        # The RMS shortcut overstates the admissible displacement in this
        # exact synthetic pair. A shared bug that replaced both moments
        # with the same expression would pass a mere monotonicity check.
        central = result["cases"][0]["summaries"]["first_unit"]["pairs"]
        self.assertEqual(central["correct"], {"below": 2, "ties": 0})
        self.assertEqual(central["rms_control"], {"below": 3, "ties": 0})
        self.assertLess(central["bound_ep"][1], central["mean_ep"][1])
        self.assertLess(central["mean_ep"][1] ** 2, central["allocation_variance_ep2"][1])
        for case in result["cases"]:
            self.assertEqual(set(case["summaries"]), set(study.BENCHMARKS))
            # Exposure-weighted centering must sum to zero in cumulative EP.
            observed = case["summaries"]["opportunity_weighted"]["signed"]["mean_ep"]
            self.assertAlmostEqual(sum(observed), 0, places=10)
            # Equal-player centering applies on the per-opportunity scale.
            equal = case["summaries"]["equal_player"]["signed"]["mean_ep"]
            self.assertAlmostEqual(sum(equal / study.COUNTS), 0, places=10)
            for key, targets in case["summaries"].items():
                with self.subTest(key=key):
                    player = np.array(targets["signed"]["mean_ep"])
                    np.testing.assert_allclose(
                        targets["pairs"]["mean_ep"],
                        player[[0, 0, 1]] - player[[1, 2, 2]],
                        atol=1e-10,
                    )
                    for diagnostic in targets.values():
                        self.assertLessEqual(
                            diagnostic["correct"]["below"], diagnostic["rms_control"]["below"]
                        )

    def test_constant_offset_cancels_and_lost_games_fail(self):
        y = np.concatenate(study.SCORES)
        q, o = np.log([4.0, 400.0]), np.log([40.0, 5.0])
        for reference in (False, True):
            outputs = study.conditional(y, q, o, reference)
            shifted = study.conditional(y + 6, q, o, reference)
            for a, b in zip(outputs, shifted):
                np.testing.assert_allclose(a, b, atol=1e-10)
        broken = study.GAMES.copy()
        broken[0, 0] = 0
        with patch.object(study, "GAMES", broken):
            with self.assertRaisesRegex(ValueError, "game ledger"):
                study.integrate(y, 0, 12)

    def test_wrong_moment_negative_control_and_boundary(self):
        result = study.summarize(
            np.array([-1.0, 2.0, 3.0]), np.array([0.9, 2.0, 1.0]), np.array([2.0, 5.0, 9.0])
        )
        self.assertEqual(result["correct"], dict(below=0, ties=1))
        self.assertEqual(result["rms_control"], dict(below=2, ties=1))
