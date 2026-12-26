"""Synthetic chart vintages and fixed-effect season contrasts."""

from dataclasses import replace
from datetime import timedelta
import unittest

from scripts import chart_timing as timing
from scripts.chart_hourly import verify_reversals
from scripts.chart_sensitivity import changes, evaluate
from test_pregame_inputs import chart, game, CUTOFF


class ChartTimingTests(unittest.TestCase):
    def setUp(self):
        self.home = game()
        self.key = ("ATL", self.home.game_id, "QB")

    def rows(self, hours):
        stamp = self.home.kickoff - timedelta(hours=hours)
        return chart(dt=stamp.isoformat(), defense=16)

    def test_strict_lag_and_real_kickoff_age(self):
        for lag in (0, 24, 48):
            view = timing.chart([self.home], self.rows(lag) + self.rows(72), lag)
            cell = view[self.key]
            self.assertEqual(cell.time, self.home.kickoff - timedelta(hours=72))
            self.assertFalse(cell.issues)
            stale = timing.chart([self.home], self.rows(73), lag)
            self.assertEqual(stale[self.key].issues, ("stale_snapshot",))
        with self.assertRaises(ValueError):
            timing.chart([self.home], self.rows(10), -1)

    def test_receipt_must_be_complete_and_bad_selection_never_rolls_back(self):
        t = self.home.kickoff
        earlier = t - timedelta(hours=1)
        receipts = [("new", t, earlier)]
        view = timing.as_recorded([self.home], receipts, lambda _: self.fail("future read"))
        self.assertEqual(view[self.key].issues, ("no_prior_receipt",))
        receipts.extend(
            [
                ("old", earlier, earlier),
                ("older", earlier - timedelta(hours=1), earlier - timedelta(hours=1)),
            ]
        )
        files = {"old": self.rows(0.5), "older": self.rows(10)}
        view = timing.as_recorded([self.home], receipts, files.__getitem__)
        self.assertEqual(view[self.key].issues, ("snapshot_after_retrieval",))
        dup = self.rows(2)
        files["old"] = self.rows(4) + dup + [next(row for row in dup if row["pos_abb"] == "QB")]
        view = timing.as_recorded([self.home], receipts, files.__getitem__)
        self.assertIn("missing_or_ambiguous_first_unit_slot", view[self.key].issues)
        self.assertFalse(view["ATL", self.home.game_id, "CB"].issues)

    def test_dispositions_keep_irregular_schedules_and_conflicting_aliases(self):
        games = [self.home, game("TB"), game(game_id="2026_02_ATL_KC")]
        weights = timing.cell_weights(games)
        self.assertEqual(sorted(weights.values()), [0.25, 0.25, 0.5])
        original = timing.chart(games, self.rows(12) + chart("TB", defense=16))
        side = dict(original)
        side[self.key] = replace(side[self.key], members=(("00-0002109", "12345"),))
        self.assertIn(
            "cross_receipt_identity_conflict", timing.reconcile(original, side)[self.key].issues
        )
        side[self.key] = timing.Cell(None, (), ("no_prior_receipt",))
        counts = timing.compare(weights, original, side, "QB")["dispositions"]
        self.assertEqual(counts["no_prior_receipt"], {"cells": 1, "mass": 0.25})
        self.assertEqual(counts["same_members_and_time"]["mass"], 0.75)
        with self.assertRaises(ValueError):
            timing.cell_weights(games + games[:1])

    def test_cold_qb_changes_only_primary_membership(self):
        games = [self.home, game("TB")]
        original = timing.chart(games, self.rows(12) + chart("TB", defense=16))
        gid = self.home.game_id
        away = ("TB", gid, "QB")
        a = original[self.key].members[0][0]
        b = original[away].members[0][0]
        c = "00-0009900"
        names = [prefix + p for prefix in ("qb/", "innovation/2026/") for p in (a, b, c)]
        players = [a, a, a, b]

        def value(p, n, sign):
            return dict(
                player_id=p,
                opportunities=n,
                game_ledger=[dict(opportunities=n)],
                benchmarks={
                    key: dict(expected_points=n * (sign - center))
                    for key, center in (
                        ("first_unit", 0),
                        ("equal_player", 0),
                        ("opportunity_weighted", 0.5),
                    )
                },
            )

        ctx = dict(
            current=[
                dict(
                    issues=[],
                    actors=dict(dropback=p, target=None),
                    game_id=gid,
                    play_id=i,
                    offense_team="ATL" if p == a else "TB",
                )
                for i, p in enumerate(players)
            ],
            models=dict(evolving=dict(names=names, coefficients=[0.75, -1, 1, 0.25, 0, 1])),
            values=[value(a, 3, 1), value(b, 1, -1)],
            parent=dict(
                season=dict(
                    benchmark_weights=dict(
                        first_unit={a: 0.5, b: 0.5},
                        equal_player={a: 0.5, b: 0.5},
                        opportunity_weighted={a: 0.75, b: 0.25},
                    )
                )
            ),
        )
        evidence = dict(
            player_games=[
                dict(
                    player_id=p,
                    game_id=gid,
                    team="ATL" if p == a else "TB",
                    issues=[],
                    source_position_role="QB",
                )
                for p in (a, b, c)
            ]
        )

        def run(view, reference=False):
            return evaluate(ctx, evidence, games, CUTOFF, view, reference=reference)

        self.assertEqual(run(original, True)["signed"]["max_absolute_change_ep"], 0)
        alt = dict(original)
        alt[away] = replace(alt[away], members=((c, "9900"),))
        r = run(alt)
        self.assertEqual(r["without_observed_dropbacks"], 1)
        self.assertEqual(r["signed"]["reversals"], 1)
        self.assertEqual(r["signed"]["min_change_ep"], -4.5)
        self.assertEqual(r["pairs"]["min_change_ep"], -3)
        sets = verify_reversals(ctx, alt, games, r)
        self.assertEqual(sets["signed"], {0})
        with self.assertRaisesRegex(ValueError, "different reversal counts"):
            verify_reversals(ctx, alt, games, dict(r, signed=dict(r["signed"], reversals=0)))
        model = ctx["models"]["evolving"]
        model["names"][-1] = "unrelated"
        self.assertEqual(run(alt), {"complete": False, "blockers": {"missing_coefficient": 1}})
        model["names"][-1] = "innovation/2026/" + c
        evidence["player_games"].pop()
        self.assertFalse(run(alt)["complete"])
        alt[away] = timing.Cell(None, (), ("no_prior_receipt",))
        self.assertFalse(run(alt)["complete"])
        with self.assertRaisesRegex(ValueError, "reference incomplete"):
            run(alt, True)

    def test_pairs_keep_ties_and_equal_volume(self):
        r = changes([3, 3, 2], [3, 2, -1], [0, -1, -3], 1)
        self.assertEqual(r["equal_workload_pairs"], 1)
        self.assertEqual(r["signed"]["ties_either"], 1)
        self.assertEqual(r["signed"]["reversals"], 1)
        with self.assertRaisesRegex(ValueError, "EP mismatch"):
            changes([3, 3], [3, 1], [1, -2], 1)
