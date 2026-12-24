"""Independent small known answers for QB allocation sensitivity."""

from dataclasses import replace
from math import pi, sqrt
import unittest

import numpy as np

from nfl_value.multiseason_math import contrast, variance_cells
from nfl_value.variance_mixture import integrate, system
from scripts.qb_allocation import report, scale_moments, stress
from scripts.qb_allocation_study import analyze
from scripts.qb_components import incidence


def fixture():
    # A and B share a team. D is a first-unit QB with zero observations.
    rows = [dict(qb=q, offense_team=t, game_id="2026_01_foo") for q, t in zip("aabbccc", "xxxxyyy")]
    names = (
        ["constant"]
        + [f"qb/{q}" for q in "abcd"]
        + [f"innovation/2026/{q}" for q in "abcd"]
        + ["offense/2026/x", "offense/2026/y"]
    )
    x = [
        [
            int(
                name
                in (
                    "constant",
                    "qb/" + r["qb"],
                    "innovation/2026/" + r["qb"],
                    "offense/2026/" + r["offense_team"],
                )
            )
            for name in names
        ]
        for r in rows
    ]
    d = system(x, names, 1, [r["game_id"] for r in rows])
    counts = np.array([2, 2, 3])
    matrix = np.array(
        [
            contrast(names, q, count, w, season=2026)
            for w in (
                {"d": 1},
                {"a": 1 / 3, "b": 1 / 3, "c": 1 / 3},
                {"a": 2 / 7, "b": 2 / 7, "c": 3 / 7},
            )
            for q, count in zip("abc", counts)
        ]
    )
    graph = incidence(rows, names, matrix)
    cells = variance_cells(
        d, "evolving", {"precision_grid": [2.0, 8.0], "innovation_sd_ratio": 1.0}
    )
    fit = integrate(d, [0, -1, 0, 1, 1, 2, 3], matrix, cells, shape=3, scale=4.5)
    return d, matrix, counts, graph, fit, cells


class AllocationTests(unittest.TestCase):
    def test_sigma_uses_first_moment_instead_of_rms(self):
        mean, second = scale_moments(2, [1, 9])
        np.testing.assert_allclose(mean, [sqrt(pi) / 2, 3 * sqrt(pi) / 2])
        np.testing.assert_allclose(second, [1, 9])
        with self.assertRaises(ValueError):
            scale_moments(1, [1])
        with self.assertRaises(ValueError):
            scale_moments(3, [np.nan])

    def test_hand_derived_cold_and_shared_component_bounds(self):
        d, matrix, _, graph, fit, cells = fixture()
        result = stress(d, matrix, graph, fit, cells, ([0, 0], [1, 2]), 2)
        # Two independent QB terms with precision p give combined cost p/2
        # per QB. Add offense cost once per team. D has no team.
        mean, second = scale_moments(fit["shape"], fit["scale"][:, 0])
        signed = pair = anchor = allocation = 0.0
        for i, c in enumerate(cells):
            p, t = c["precision"]["qb"], c["precision"]["offense"]
            team_x, team_y, cold = 1 / (p + t), 1 / (p / 2 + t), 2 / p
            w = fit["weights"][i, 0]
            signed += w * mean[i] * 2 * sqrt(team_x + cold)
            # 2*(A-D)-3*(C-D) contains D only once.
            pair += w * mean[i] * sqrt(4 * team_x + 9 * team_y + cold)
            anchor += w * mean[i] * 2 * cold / sqrt(team_y + cold)
            allocation += w * second[i] * 4 * (team_x + cold)
        self.assertAlmostEqual(result.radius_one_ep[0], signed)
        self.assertAlmostEqual(result.pair_radius_one_ep[0], 0)
        self.assertAlmostEqual(result.pair_radius_one_ep[1], pair)
        self.assertAlmostEqual(result.common_ep[0], anchor)
        self.assertAlmostEqual(result.allocation[0], allocation)
        self.assertLess(pair, result.radius_one_ep[0] + result.radius_one_ep[2])
        self.assertGreater(result.between_cells[0], 0)

    def test_one_scenario_preserves_fitted_values_and_equal_volume_order(self):
        data = fixture()
        summaries, movement = analyze(*data)
        self.assertLess(movement, 1e-12)
        for summary in summaries.values():
            self.assertEqual(summary["signed"]["targets"], 3)
            self.assertEqual(summary["pairs"]["targets"], 3)
            self.assertEqual(summary["same_component_pairs"]["invariant"], 1)
            self.assertEqual(summary["same_component_equal_volume"], 1)
            self.assertAlmostEqual(sum(s[2] for s in summary["variance_shares"].values()), 1)

    def test_unequal_volume_changes_shared_team_difference(self):
        d, matrix, _, graph, fit, cells = fixture()
        # Double one workload. The per-play group shift still cancels,
        # but the cumulative difference retains one copy of the old loading.
        matrix[1] *= 2
        graph.shifts[1] *= 2
        fit["location"][:, 1] *= 2
        fit["diagonal"][:, 1] *= 4
        result = stress(d, matrix, graph, fit, cells, ([0], [1]), 0)
        self.assertAlmostEqual(result.pair_radius_one_ep[0], result.radius_one_ep[0])

    def test_ties_and_undefined_minimum_radius(self):
        summary = report(
            np.array([-1.0, 1, 0, 2, -3]), np.array([2.0, 1, 1, 0, 4]), np.array([2.0, 0, 0, 0, -4])
        )
        self.assertEqual(summary["baseline_ties"], 1)
        self.assertEqual(summary["unit_boundary"], 1)
        self.assertEqual(summary["individual_reversals"], 2)
        self.assertEqual(summary["shared_plus_reversals"], 1)
        self.assertEqual(summary["shared_minus_reversals"], 1)
        self.assertEqual(summary["invariant"], 1)
        self.assertEqual(summary["finite_radii"], 4)
        self.assertIsNone(report(*[np.array([])] * 3)["bound_ep"])
        with self.assertRaises(ValueError):
            report(np.array([1]), np.array([0]), np.array([2]))

    def test_reject_wrong_cost_rank_weight_and_negative_remainder(self):
        d, matrix, _, graph, fit, cells = fixture()
        for wrong in [replace(graph, rank=0), replace(graph, teams=graph.teams + 1)]:
            with self.assertRaises(ValueError):
                stress(d, matrix, wrong, fit, cells, ([0], [2]), 0)
        for key in ("weights", "diagonal"):
            bad = {**fit, key: np.zeros_like(fit[key])}
            with self.assertRaises(ValueError):
                stress(d, matrix, graph, bad, cells, ([0], [2]), 0)
