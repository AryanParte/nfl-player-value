"""Synthetic coefficient and response-space controls for the archived geometry audit."""

from dataclasses import replace
from statistics import NormalDist
import unittest
from unittest.mock import patch

import numpy as np

from nfl_value.variance_mixture import system
from scripts import qb_support as audit
from scripts.qb_components import incidence
from scripts.qb_support_study import summaries


def paired():
    pairs = np.repeat(np.eye(2), 2, axis=0)
    return system(
        np.column_stack([np.ones(4), pairs, pairs]),
        ["context/constant", "qb/a", "qb/b", "offense/a", "offense/b"],
        1,
    )


class SupportTest(unittest.TestCase):
    def test_perfect_alias_half_of_qb_variance_cannot_be_removed(self):
        result = audit.support(paired(), [[0, 1, -1, 0, 0]], 400)
        self.assertEqual((result.rank, result.oracle_rank), (1, 2))
        self.assertAlmostEqual(result.prior[0], 2 / 400)
        self.assertAlmostEqual(result.floor[0], 1 / 400)
        self.assertAlmostEqual(result.oracle_floor[0], 1 / 400)
        for copies, value in result.repeated.items():
            self.assertAlmostEqual(value[0], (1 + 1 / (1 + copies * 4 / 400)) / 400)
        # Even infinitely many repetitions leave a team/QB split.
        tilted = audit.support(paired(), [[0, 1, -1, 0, 0]], 100)
        self.assertAlmostEqual(tilted.floor[0], 2 / (100 + 400))

    def test_flat_context_alias_can_disappear_with_known_offset(self):
        d = system([[1, 1, 0], [1, 1, 0]], ["intercept", "qb/a", "qb/cold"], 1)
        result = audit.support(d, [[0, 1, -1], [0, 0, 1]], 400)
        np.testing.assert_allclose(result.floor, result.prior)
        np.testing.assert_allclose(result.oracle_floor, [1 / 400, 1 / 400])
        np.testing.assert_allclose(result.error_terms["noise"], 0, atol=1e-14)
        probabilities = audit.inclusion(result)
        expected = 2 * NormalDist().cdf(NormalDist().inv_cdf(0.975) / 2) - 1
        np.testing.assert_allclose(probabilities["qb_pair_x4"], expected)
        np.testing.assert_allclose(probabilities["offense_x4"], 0.95)

    def test_explicit_games_repeated_rows_and_true_response_perturbations(self):
        # Signed, cumulative differences from a shared 25/75 benchmark.
        x = np.array(
            [
                [1, 0, 1, 0, 1, 0, 1, 0],
                [1, 1, 1, 0, 1, 0, 1, 1],
                [1, 1, 0, 1, 0, 1, 0, 1],
                [1, 0, 0, 1, 0, 1, 1, 0],
                [1, 1, 0, 1, 0, 1, 1, 1],
                [1, 0, 1, 0, 1, 0, 0, 1],
            ]
        )
        d = system(
            x,
            [
                "intercept",
                "down",
                "qb/a",
                "qb/b",
                "innovation/a",
                "innovation/b",
                "offense/t",
                "defense/d",
            ],
            2,
            ["g"] * 3 + ["h"] * 3,
        )
        matrix = np.outer([3 * 0.75, -3 * 0.25], [0, 0, 1, -1, 1, -1, 0, 0])
        full = np.column_stack([x, np.repeat(np.eye(2), 3, axis=0)])
        target = np.pad(matrix, ((0, 0), (0, 2)))
        for precision in (100, 400, 1600):
            penalty = np.array([0, 0] + [precision] * 4 + [400] * 4)
            result = audit.support(d, matrix, precision)
            for k, value in result.repeated.items():
                rows = np.tile(full, (k, 1))
                ref = np.linalg.inv(rows.T @ rows + np.diag(penalty))
                np.testing.assert_allclose(value, np.diag(target @ ref @ target.T))
            # Solve once per unit play shock. Perturb each random coefficient in
            # observation space and subtract its true direct effect on the target.
            gains = target @ np.linalg.solve(full.T @ full + np.diag(penalty), full.T)
            np.testing.assert_allclose(gains @ full[:, :2], 0, atol=1e-13)
            errors = (gains @ full - target)[:, 2:] / np.sqrt(penalty[2:])
            np.testing.assert_allclose(result.error_terms["noise"], np.sum(gains**2, axis=1))
            for group, indices in {
                "qb": [0, 1],
                "innovation": [2, 3],
                "offense": [4],
                "defense": [5],
                "game": [6, 7],
            }.items():
                np.testing.assert_allclose(
                    result.error_terms[group], np.sum(errors[:, indices] ** 2, axis=1)
                )
            # Direct null projections from rectangular designs, without Gram matrices.
            for selected, expected in (
                (np.arange(2, 10), result.floor),
                (np.arange(2, 7), result.oracle_floor),
            ):
                scales = np.sqrt(penalty[selected])
                z = full[:, selected] / scales
                if len(selected) == 8:
                    context = full[:, :2]
                    z = z - context @ np.linalg.lstsq(context, z, rcond=None)[0]
                residual = (target[:, selected] / scales) @ (
                    np.eye(len(selected)) - np.linalg.pinv(z) @ z
                )
                # Only the known-offset projection vanishes. Compare that case
                # in prior units so we never divide by a zero projection.
                np.testing.assert_allclose(
                    expected / result.prior,
                    np.sum(residual**2, axis=1) / result.prior,
                    atol=1e-22,
                    rtol=1e-11,
                )

    def test_refuse_non_qb_unknown_singular_or_inconsistent_inputs(self):
        for row in (
            [1, 1, 0, 0, 0],
            [0, 1, 0, 1, 0],
            [0, 0, 0, 0, 0],
            [0, 1, np.nan, 0, 0],
            [0, 1],
        ):
            with self.assertRaises(ValueError):
                audit.support(paired(), [row], 400)
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            audit._spectrum(np.diag([1, 1e-10]), np.eye(2))
        with self.assertRaisesRegex(ValueError, "invalid projected"):
            audit._spectrum(np.diag([1, -0.1]), np.eye(2))
        matrix = [[0, 1, -1, 0, 0]]
        with patch.object(audit, "cell", return_value={"diagonal": np.array([0.01])}):
            with self.assertRaisesRegex(ValueError, "inconsistent"):
                audit.support(paired(), matrix, 400)
        result = audit.support(paired(), matrix, 400)
        with self.assertRaisesRegex(ValueError, "matched"):
            audit.inclusion(replace(result, repeated={1: result.repeated[1] * 0.8}))

    def test_component_shifts_connect_only_by_team_season_and_keep_cold_years(self):
        names = [
            "qb/a",
            "qb/b",
            "qb/c",
            "innovation/2025/a",
            "innovation/2026/a",
            "innovation/2026/b",
            "innovation/2026/c",
            "offense/2025/x",
            "offense/2026/y",
            "offense/2026/z",
        ]
        matrix = np.array(
            [[1, -1, 0, 0, 1, -1, 0, 0, 0, 0], [1, 0, -1, 0, 1, 0, -1, 0, 0, 0]], dtype=float
        )

        def play(year, player, team):
            return {"qb": player, "game_id": f"{year}_01", "offense_team": team}

        rows = [play(2025, "a", "x"), play(2026, "a", "y"), play(2026, "b", "z")]
        graph = incidence(rows, names, matrix)
        self.assertEqual((graph.rank, graph.current_components), (3, 3))
        # Conditioning a on last year's observed sum leaves 2 - 1/3 = 5/3
        # prior units this year, then 5/8 after observing the new sum.
        np.testing.assert_allclose(graph.variances(400), [(5 / 8 + 2 / 3) / 400, (5 / 8 + 2) / 400])
        linked = incidence(rows + [play(2026, "a", "z")], names, matrix)
        self.assertEqual((linked.rank, linked.current_components), (4, 2))
        self.assertEqual(linked.variances(400)[0], 0)
        matrix[0, 0] = 0
        with self.assertRaisesRegex(ValueError, "combined"):
            incidence(rows, names, matrix)

    def test_groups_do_not_move_when_oracle_ratio_is_undefined(self):
        counts = np.array([1, 2, 3, 3, 5])
        groups = summaries({"value": counts}, counts, valid=counts > 1)
        self.assertEqual(groups["single"], {"n": 0, "value": None})
        self.assertEqual(groups["lower"]["n"], 1)
        self.assertEqual(groups["upper"]["n"], 3)
        self.assertEqual(groups["upper"]["value"], [3, 3, round(11 / 3, 10), 5])
