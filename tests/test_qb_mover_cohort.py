"""Synthetic transfer cohorts, chronology and planning checks."""

import unittest
from unittest.mock import patch

from scipy.stats import binom

from scripts import qb_mover_cohort as cohort
from scripts import qb_mover_data as data
from test_offensive_inputs import GAMES, offensive_play


def row(p, t, i=1, year=2026, w=11):
    return dict(
        qb=p,
        offense_team=t,
        game_id=f"{year}_{w:02d}_{t}_X",
        play_id=i,
        week=w,
        scheduled_kickoff=f"{year}-11-10T16:00:00+00:00",
    )


class CohortTests(unittest.TestCase):
    def test_only_prior_membership_determines_play_class(self):
        train = [row("a", "H", year=2025), row("b", "B", year=2025), row("b", "C", year=2025)]
        test = [row("a", "D"), row("b", "B"), row("a", "D", 2), row("x", "E"), row("a", "H")]
        report, indices, groups = cohort.split(train, test, 2026)
        self.assertEqual(indices, dict(mover=[0, 2], returning=[1, 4], unseen=[3]))
        self.assertEqual(groups, {"a": "a"})
        self.assertFalse(report["descriptive_feasible"])
        self.assertEqual(report["player_destinations"], 1)
        self.assertEqual(report["dropbacks_per_mover"], [2])
        self.assertEqual(
            report, cohort.split(train, [dict(t, offense_epa=-300.0) for t in test], 2026)[0]
        )

    def test_shared_prior_team_destination_or_game_creates_one_block(self):
        history = {"a": {"A"}, "b": {"A"}, "c": {"B"}, "d": {"C"}, "e": {"E"}}
        rows = [row("a", "Q"), row("b", "B"), row("c", "S"), row("d", "T"), row("e", "U")]
        rows[3]["game_id"] = rows[2]["game_id"]
        self.assertEqual(cohort.blocks(history, rows), dict(a="a", b="a", c="a", d="a", e="e"))

    def test_overlap_unknown_season_and_duplicate_keys_fail(self):
        a = row("a", "A", year=2025)
        b = row("a", "B")
        for train, test in (
            ([a], [b, b]),
            ([a], [row("a", "B", w=10)]),
            ([a], [dict(b, scheduled_kickoff=a["scheduled_kickoff"])]),
            ([b], [a]),
        ):
            with self.assertRaises(ValueError):
                cohort.split(train, test, 2026)

    def test_week_ten_cannot_reach_the_outcome_builder(self):
        gid = "2026_11_ATL_TB"
        game = dict(GAMES[0], game_id=gid, week=11, season_type="REG")
        plays = [{"game_id": "2026_10_ATL_TB"}, offensive_play(game_id=gid, epa="-1.5")]
        original = data.offensive_inputs.offensive_ledger

        def guarded(rows, **kwargs):
            rows = list(rows)
            self.assertEqual(rows, [plays[1]])
            return original(rows, **kwargs)

        with patch.object(data.offensive_inputs, "offensive_ledger", side_effect=guarded):
            result = data.test_ledger(plays, [game, dict(game, game_id="2026_10_ATL_TB", week=10)])
        self.assertEqual(result["plays"][0]["offense_epa"], -1.5)

    def test_planning_matches_independent_binomial_survival(self):
        n = cohort.target()["units"]
        for size in range(n + 6):
            threshold = next(
                (i for i in range(size + 1) if binom.sf(i - 1, size, 0.5) <= 0.05), None
            )
            plan = cohort.planning(size)
            self.assertEqual(plan["critical_wins"], threshold)
            power = binom.sf(threshold - 1, size, 0.75) if threshold else 0
            self.assertAlmostEqual(plan["power"], power)
            if size <= n:
                self.assertEqual(size == n, power >= 0.8)
