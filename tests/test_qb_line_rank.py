"""Synthetic identifiability checks. No NFL outcomes."""

import unittest

import numpy as np

from scripts import qb_line_rank as rank
from test_qb_line import A, B, C, UNKNOWN, five


def cases(units, defenses):
    lines = {("a", i): c for i, c in enumerate(units)}
    cells = [("q", "a", d, i, i + 1) for i, d in enumerate(defenses)]
    return rank.comparisons(lines, cells)


class Estimability(unittest.TestCase):
    def test_known_swaps_confounded_by_opponent_until_crossover(self):
        confounded = cases([A, B], ["x", "y"])
        self.assertEqual(
            confounded["known_offsets"], dict(nuisance_rank=1, extra_rank=1, estimable_pairs=1)
        )
        self.assertEqual(
            confounded["opponent_intercepts"],
            dict(nuisance_rank=2, extra_rank=0, estimable_pairs=0),
        )
        crossover = cases([A, B, A], ["x", "y", "y"])
        self.assertEqual(
            crossover["opponent_intercepts"], dict(nuisance_rank=2, extra_rank=1, estimable_pairs=1)
        )

    def test_two_changes_do_not_identify_either_individual(self):
        a = cases([A, C, UNKNOWN, five(8)], ["x"] * 4)
        self.assertEqual(a["rows"], 3)
        self.assertEqual(a["known_offsets"]["extra_rank"], 2)
        self.assertEqual(a["known_offsets"]["estimable_pairs"], 0)
        self.assertEqual(a["direct_swaps"], 0)

    def test_swaps_across_teams_recover_an_indirect_pair(self):
        # A -> B swaps 0 and 5. X -> Y swaps 5 and 2. Thus 0 vs 2
        # is also identified even though it never occurs in a direct swap.
        x = five(5)
        y = type(x)(x.players[1:] + (C.players[0],))
        lines = {("a", 1): A, ("a", 2): B, ("b", 1): x, ("b", 2): y}
        a = rank.comparisons(lines, [(t, t, "d", i, 8) for t, i in lines])
        self.assertEqual(a["direct_swaps"], 2)
        self.assertEqual(a["opponent_intercepts"]["estimable_pairs"], 3)

    def test_exact_pair_classification_matches_null_projection(self):
        # Opponent B enters only after we have already seen a substitution.
        # This exercises pivot insertion out of column order.
        sample = [
            ("q", "x", "a", A.ids),
            ("q", "x", "a", B.ids),
            ("q", "x", "b", C.ids),
            ("r", "y", "b", B.ids),
            ("r", "y", "a", five(4).ids),
        ]
        players = sorted({p for *_, ids in sample for p in ids})
        design = np.array(
            [
                [t == "x", t == "y", opp == "a", opp == "b", *(p in ids for p in players)]
                for _, t, opp, ids in sample
            ],
            dtype=float,
        )
        projection = np.eye(design.shape[1]) - np.linalg.pinv(design) @ design
        for rows in (sample, list(reversed(sample))):
            _, signature = rank.fit_structure(rows, players, opponents=True)
            for i, p in enumerate(players):
                for j, q in enumerate(players):
                    self.assertEqual(
                        signature[p] == signature[q],
                        np.allclose(projection[4 + i], projection[4 + j], atol=1e-10, rtol=0),
                    )

    def test_missing_all_charts(self):
        a = cases([UNKNOWN], ["x"])
        self.assertEqual((a["rows"], a["players"], a["pairs"]), (0, 0, 0))
        self.assertEqual(a["known_offsets"]["extra_rank"], 0)

    def test_component_shifts_use_entire_comparison_population(self):
        cells = [("q", "a", "x", 1, 2), ("r", "b", "x", 2, 4)]
        weights = {"first": {"q": 1}, "equal": {"q": 0.5, "r": 0.5}}
        self.assertEqual(rank.shifts(cells, weights)["affected"], {"first": 1, "equal": 2})
        self.assertEqual(
            rank.shifts(cells + [("q", "b", "y", 3, 1)], weights)["affected"],
            {"first": 0, "equal": 0},
        )
        with self.assertRaises(ValueError):
            rank.shifts(cells, {"first": {"other": 1}})
