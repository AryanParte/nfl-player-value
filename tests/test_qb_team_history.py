"""Synthetic earlier-week comparison counts."""

import unittest

from scripts.qb_team_history import support


def cell(p, week, n, team="X"):
    return p, team, "O", f"2026_{week:02d}_{team}_O", n


class TeamHistoryTests(unittest.TestCase):
    def test_same_player_or_same_game_cannot_supply_prior_evidence(self):
        cells = [cell("a", 1, 8), cell("b", 1, 3), cell("a", 2, 10), cell("a", 1, 2, "Y")]
        r = support(cells)
        self.assertEqual(r["all"]["supported"], dict(cells=3, plays=21))
        self.assertEqual(r["different_game"]["supported"], dict(cells=2, plays=13))
        earlier = r["earlier_week"]
        self.assertEqual(earlier["supported"], dict(cells=1, plays=10))
        self.assertEqual(earlier["focal_qbs"], dict(none=1, some=1, all=0))
        self.assertEqual(earlier["comparison_plays"], dict(minimum=0, median=0, maximum=3))
        self.assertEqual(earlier["survives_any_one_game"]["cells"], 0)
        self.assertEqual(r, support(list(reversed(cells))))

    def test_game_and_qb_deletions_are_distinct(self):
        multiple_games = support([cell("a", 1, 6), cell("a", 2, 8), cell("b", 3, 5)])[
            "earlier_week"
        ]
        self.assertEqual(multiple_games["survives_any_one_game"]["plays"], 5)
        self.assertEqual(multiple_games["survives_any_one_qb"]["plays"], 0)
        multiple_peers = support([cell("a", 1, 6), cell("b", 1, 8), cell("c", 2, 3)])[
            "earlier_week"
        ]
        self.assertEqual(multiple_peers["survives_any_one_qb"]["plays"], 3)
        self.assertEqual(multiple_peers["survives_any_one_game"]["plays"], 0)
        with self.assertRaises(ValueError):
            support([cell("a", 17, 3)])
