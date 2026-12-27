"""Synthetic completions of unknown benchmark mass and source timing boundaries."""

from dataclasses import replace
from datetime import timedelta
from itertools import product
import unittest

from scripts.chart_timing import Cell
from scripts.pregame_diagnostic import envelope, identity_gaps, stale_age
from scripts.pregame_pairs import Side
from test_ingestion import csv_gzip
from test_pregame_evidence import GID, KEY, KICK, SIDE, pair


class DiagnosticTests(unittest.TestCase):
    def test_bounds_contain_every_completion_with_unequal_exposures(self):
        games = [SIDE, Side("ATL", "other", KICK), Side("TB", GID, KICK)]
        keys = [(g.team_id, g.game_id, "QB") for g in games]

        def make(names):
            return {
                k: Cell(KICK, (n,)) if n else Cell(None, (), ("missing",))
                for k, n in zip(keys, names, strict=True)
            }

        # Explicit quarter-units, including an entirely new player C.
        ref = make("ABA")
        for observed in product("AB?", repeat=3):
            view = make([None if x == "?" else x for x in observed])
            bounds = envelope(games, "QB", view, ref)["aggregate_tv"]
            distances = []
            for a, b, c in product("ABC", repeat=3):
                if all(x == "?" or x == y for x, y in zip(observed, (a, b, c), strict=True)):
                    actual = a + b + c + c
                    distances.append(sum(abs(actual.count(i) - "ABAA".count(i)) for i in "ABC") / 8)
            self.assertLessEqual(bounds[0], min(distances))
            self.assertGreaterEqual(bounds[1], max(distances))
        self.assertEqual(
            envelope(games, "QB", make(["B", "A", None]), ref)["aggregate_tv"], [0, 0.5]
        )
        self.assertEqual(envelope(games, "QB", make([None] * 3), ref)["aggregate_tv"], [0, 1])
        self.assertEqual(
            envelope(games, "QB", make([None, "C", "A"]), ref)["aggregate_tv"], [0.25, 0.5]
        )
        self.assertEqual(envelope(games, "QB", make("BCC"), ref)["aggregate_tv"], [0.75, 0.75])
        ref[KEY] = Cell(None, (), ("missing",))
        self.assertIsNone(envelope(games, "QB", make("ABB"), ref))

    def test_changes_with_unmatched_time_and_multiple_members(self):
        key = SIDE.team_id, GID, "LB"
        first = {key: Cell(KICK - timedelta(hours=2), ("X", "Y", "Z"))}
        other = {key: Cell(KICK - timedelta(hours=1), ("Y", "Z"))}
        result = envelope([SIDE], "LB", first, other)
        self.assertEqual(result["changes"], {"different_time": 1})
        for v in result["aggregate_tv"]:
            self.assertAlmostEqual(v, 1 / 3)

        revised = {key: replace(other[key], time=first[key].time)}
        self.assertEqual(envelope([SIDE], "LB", first, revised)["changes"], {"same_time": 1})

    def test_split_freshness_at_exact_deadline(self):
        stamp = KICK - timedelta(hours=74)
        boundary = replace(pair(hours=73), available=KICK - timedelta(hours=72))
        gap = stale_age(KICK, boundary, stamp)
        self.assertFalse(gap["availability_alone_too_old"])
        self.assertEqual(gap["seconds_to_availability"], 3600)
        self.assertEqual(gap["seconds_to_retrieval"], 3600)
        self.assertTrue(stale_age(KICK, pair(hours=73), stamp)["availability_alone_too_old"])
        with self.assertRaises(ValueError):
            stale_age(KICK, pair(hours=70), KICK - timedelta(hours=72))
        with self.assertRaises(ValueError):
            stale_age(KICK, pair(hours=75), stamp)

    def test_slot_check_does_not_substitute_second_string_or_offense(self):
        base = pair()
        rows = list(base.rows())
        first = next(row for row in rows if row["team"] == "ATL" and row["pos_abb"] == "LDT")
        rows.append(dict(first, pos_rank="2"))
        first["gsis_id"] = ""
        gaps = identity_gaps(replace(base, charts=csv_gzip(rows)))
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["failed"], ["gsis_id"])
        self.assertEqual(gaps[0]["position"], "LDT")
