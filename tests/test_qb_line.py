"""Known-answer tests for line support and missing participation."""

from datetime import timedelta
from itertools import product
import unittest

from test_pregame_inputs import chart, game
from scripts import qb_line as line


def five(start=0):
    return line.Chart(tuple((str(i), str(i + 10)) for i in range(start, start + 5)))


A, B, C = five(), five(1), five(2)
UNKNOWN = line.Chart(issues=("missing_week",))


def report(sequence):
    weeks = {str(i): i for i in range(len(sequence))}
    cells = [("qb", "a", "b", g, i + 1) for g, i in weeks.items()]
    lines = {("a", g): sequence[i] for g, i in weeks.items()}
    return line.variation(lines, weeks, reversed(cells))


class Timing(unittest.TestCase):
    def test_strict_boundary_and_deterministic_ties(self):
        g = game()
        prior = g.kickoff - timedelta(seconds=1)
        self.assertEqual(line.archives([g], {"same": g.kickoff}), {None: [g]})
        self.assertEqual(line.archives([g], {"a": prior, "b": prior, "c": g.kickoff}), {"b": [g]})

    def test_latest_incomplete_does_not_backfill_and_future_stamps_fail(self):
        g = game()
        key = g.team_id, g.game_id
        self.assertEqual(
            line.select(chart(), [g], g.kickoff)[key].ids,
            tuple(f"00-{i:07d}" for i in range(2103, 2108)),
        )
        latest = chart(dt="2026-09-13T08:00:00Z")
        del latest[3]
        result = line.select(chart() + latest, [g], g.kickoff)[key]
        self.assertTrue(result.issues)
        self.assertFalse(result.players)
        observed = g.kickoff - timedelta(hours=11)
        self.assertIn("snapshot_after_retrieval", line.select(chart(), [g], observed)[key].issues)

    def test_no_duplicate_players(self):
        with self.assertRaises(ValueError):
            line.Chart(A.players[:4] + (A.players[0],))
        with self.assertRaises(ValueError):
            line.Chart(A.players[:4] + (("other", A.players[0][1]),))

    def test_identity_screen_is_independent_of_slot_and_does_not_fill_by_alias(self):
        rows = [
            dict(
                player_id=p,
                espn_id=e,
                team="a",
                week=1,
                game_type="REG",
                primary_position="OL",
                issues=["primary_position_unreviewed"],
            )
            for p, e in A.players
        ]

        def screen(obs):
            result, summary = line.corroborate({("a", "g"): A}, {"g": 1}, obs)
            return result["a", "g"], summary

        self.assertEqual(screen(rows), (A, dict(literal_labels={"OL": 5}, affected_sides={})))
        for update, reason in [
            ({"team": "b"}, "team_conflict"),
            ({"player_id": None}, "missing_week"),
            ({"espn_id": "999"}, "espn_conflict"),
            ({"primary_position": "QB"}, "incompatible_position"),
            ({"issues": ["missing_roster_status"]}, "weekly_issue"),
            ({"week": 2}, "missing_week"),
        ]:
            with self.subTest(update=update):
                c, _ = screen([dict(rows[0], **update), *rows[1:]])
                self.assertIn(reason, c.issues)
                self.assertFalse(c.players)
        self.assertIn("ambiguous_week", screen(rows + [dict(rows[0], team="b")])[0].issues)
        self.assertIn("espn_conflict", screen(rows + [dict(rows[0], player_id="other")])[0].issues)


class Comparisons(unittest.TestCase):
    def test_no_bridge_through_unknown_or_credit_for_slot_swap(self):
        swap = line.Chart(tuple(reversed(A.players)))
        stats = report([A, swap, UNKNOWN, B, B])
        self.assertEqual(stats["transitions"], dict(first=1, permuted=1, unknown=2, unchanged=1))
        self.assertEqual(stats["changed_slots"], {"4": 1})
        self.assertEqual(stats["support"]["all_plays"], 15)
        self.assertEqual(stats["support"]["deletion_stable_plays"], 12)
        self.assertEqual(report([A, swap])["support"]["multiple_sets_plays"], 0)

    def test_robustness_matches_exhaustive_deletion(self):
        for cohort in product((A, B, C, UNKNOWN), repeat=4):
            played = [frozenset(c.ids) for c in cohort if c.ids]
            robust = bool(played) and all(
                len(set(played[:i] + played[i + 1 :])) > 1 for i in range(len(played))
            )
            self.assertEqual(
                report(cohort)["support"]["deletion_stable_cells"], len(played) if robust else 0
            )

    def test_same_qb_different_team_and_shared_games(self):
        lines = {("a", "g"): A, ("b", "h"): B}
        cells = [("q", "a", "x", "g", 15), ("q", "b", "x", "h", 8), ("r", "a", "x", "g", 7)]
        result = line.variation(lines, {"g": 1, "h": 2}, cells)
        self.assertEqual(result["support"]["all_plays"], 30)
        self.assertEqual(result["team_games"], 2)
        self.assertEqual(result["transitions"], {"first": 3})
        self.assertEqual(result["support"]["multiple_sets_cells"], 0)
        with self.assertRaises(ValueError):
            line.variation(lines, {"g": 1, "h": 2}, cells + cells[:1])
        with self.assertRaises(ValueError):
            line.variation(lines, {"g": 1, "h": 2}, cells[:1])

    def test_full_partial_absent_and_unknown_snap_evidence(self):
        full = list(A.ids) + list("abcdef")
        partial = full[1:] + ["g"]
        none = list("abcdefghijk")
        grouped = line.agreement(
            {"a": A, "b": B, "c": UNKNOWN, "d": A},
            [("a", full), ("a", partial), ("c", full), ("b", none), ("d", full)],
        )
        self.assertEqual(grouped["snaps"], {"5": 2, "4": 1, "0": 1, "unknown": 1})
        self.assertEqual(grouped["team_games"], dict(always=1, sometimes=1, never=1, unknown=1))
        with self.assertRaises(ValueError):
            line.agreement({"a": A}, [("a", full[:-1] + [full[0]])])
