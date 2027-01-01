"""Check the unique path calculation and critical-game interpretation."""

import unittest

from scripts import qb_link_strength as study
from test_pregame_followup import event, GID
from test_offensive_inputs import PASSER


class StrengthTests(unittest.TestCase):
    def test_two_edges_same_game_and_repeated_exposure(self):
        counts = {
            ("p", "A", "1"): 2,
            ("p", "A", "2"): 2,
            ("p", "B", "3"): 2,
            ("q", "B", "3"): 2,
            ("q", "C", "4"): 4,
        }
        result = study.analyze(set("ABCD"), set("1234"), counts)
        self.assertEqual(result["fragile"], 3)
        self.assertEqual(result["distinct_critical_games"], 2)
        # Both QBs took plays for B in game 3. That game carries
        # (1/2+1/2)/(1/4+1/2+1/2+1/4) of the indirect squared weights.
        self.assertEqual(
            result["pairs"][-1],
            dict(edges=2, min_leg=2, squared_sum="3/2", max_game_fraction="2/3", critical_games=2),
        )
        self.assertEqual(sorted(x["critical_games"] for x in result["pairs"]), [1, 2, 2])

    def test_balanced_link_has_no_critical_game(self):
        counts = {("p", t, t + g): 5 for t in "AB" for g in "12"}
        result = study.analyze(set("AB"), {g for p, t, g in counts}, counts)
        self.assertEqual(result["fragile"], 0)
        self.assertEqual(
            result["pairs"],
            [
                dict(
                    edges=1,
                    min_leg=10,
                    squared_sum="1/5",
                    max_game_fraction="1/4",
                    critical_games=0,
                )
            ],
        )
        self.assertEqual(study.analyze(set("AB"), set(), {})["pairs"], [])

    def test_unsupported_paths_fail_closed(self):
        for links in (
            {"p": set("ABC")},
            {"p": set("AB"), "q": set("AB")},
            {"p": set("AB"), "q": set("BC"), "r": set("CA")},
        ):
            with self.assertRaisesRegex(ValueError, "forest"):
                study.paths(set("ABC"), links)

    def test_aborted_play_cannot_create_an_extra_team_link(self):
        p = event(1, aborted_play="1")
        key = PASSER, "ATL", GID
        # Even a valid nominal passer does not resolve an aborted event.
        counts, issues = study.aggregate([p], {(GID, 1): ("ATL", None)}, {key: "QB"})
        self.assertFalse(counts)
        self.assertEqual(issues, {"aborted_actor_requires_review": 1})

    def test_unknown_actor_classification_and_inventory(self):
        plays = [event(1), event(2, passer_player_id=""), event(3, qb_kneel="NA")]
        keys = {(GID, k): ("ATL", PASSER if k == 1 else None) for k in (1, 2, 3)}
        key = PASSER, "ATL", GID
        counts, issues = study.aggregate(plays, keys, {key: "QB"})
        self.assertEqual(counts, {key: 1})
        self.assertEqual(issues, dict(unknown_exclusion_flag=1, missing_dropback_actor=1))
        with self.assertRaisesRegex(ValueError, "inventory"):
            study.aggregate(plays[1:], keys, {})
