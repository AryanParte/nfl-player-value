"""Synthetic controls for scheduled fixtures, completion and chart support."""

from collections import Counter
from dataclasses import replace
from datetime import timedelta
from itertools import product
import unittest

from scripts import dropback_support as support
from scripts import pregame_followup as follow
from scripts.chart_timing import Cell, ROLES
from scripts.pregame_evidence import lock
from scripts.pregame_identity import check_roster
from scripts.pregame_pairs import Side
from test_ingestion import roster
from test_offensive_inputs import offensive_play, end_play, PASSER, RUNNER
from test_pregame_evidence import SIDE, GID, KEY, KICK, pair

LATE = KICK + timedelta(hours=6)
SIDES = [SIDE, Side("TB", GID, KICK)]
SCHEDULE = {
    GID: dict(
        season_type="REG",
        week=16,
        gameday="2026-12-27",
        scheduled_kickoff=KICK.isoformat(),
        away_team="ATL",
        home_team="TB",
        away_score=3,
        home_score=7,
    )
}
END = dict(end_play(), game_id=GID)


def event(n=1, **changes):
    return offensive_play(play_id=str(n), game_id=GID, **changes)


class CohortTests(unittest.TestCase):
    def assess(self, schedule=SCHEDULE, rows=(END,), observed=LATE, cutoff=LATE):
        return follow.cohort(pair().schedule, schedule, rows, cutoff, observed, observed)

    def test_completion_needs_both_feeds_after_kickoff_and_valid_marker(self):
        self.assertTrue(self.assess()["complete"])
        for rows, reason in [
            ([], "missing_pbp"),
            ([event()], "missing_or_duplicate_end_marker"),
            ([dict(END, total_home_score="6")], "score_disagreement"),
            ([dict(END, qtr="3")], "invalid_end_marker_clock"),
        ]:
            self.assertEqual(self.assess(rows=rows)["games"][GID], reason)
        for times in [(LATE, KICK), (KICK, LATE)]:
            report = follow.cohort(pair().schedule, SCHEDULE, [END], LATE, *times)
            self.assertEqual(report["games"][GID], "early_feed")
        with self.assertRaises(ValueError):
            self.assess(cutoff=KICK)
        self.assertEqual(self.assess(rows=[], observed=KICK, cutoff=KICK)["games"][GID], "not_due")
        with self.assertRaises(ValueError):
            self.assess(observed=KICK, cutoff=KICK)

    def test_schedule_changes_never_replace_locked_games(self):
        self.assertEqual(self.assess({})["games"][GID], "missing_game")
        for change in [
            dict(away_team="NYG"),
            dict(week=15),
            dict(gameday="2026-12-28"),
            dict(scheduled_kickoff=LATE.isoformat()),
        ]:
            report = self.assess({GID: dict(SCHEDULE[GID], **change)})
            self.assertEqual(report["games"][GID], "schedule_changed")
        report = self.assess(dict(SCHEDULE, other=SCHEDULE[GID]))
        self.assertFalse(report["complete"])
        self.assertEqual(report["extra_games"], ["other"])

    def test_missing_game_and_early_chart_cannot_support_a_full_comparison(self):
        source = pair()
        view, _ = lock(SIDES, [source])
        player = view[KEY].members[0][0]
        for rows, observed, expected in [([], LATE, 0), ([END], KICK, 1), ([END], LATE, 1)]:
            report = follow.compare(
                SIDES,
                view,
                self.assess(rows=rows),
                [event(passer_player_id=player)],
                source.rows(),
                observed,
            )
            self.assertEqual(report["confirmed_games"], expected)
            self.assertEqual(report["qb"]["flagged"], expected)
            self.assertEqual(report["qb"]["original"]["share_bounds"], [expected / 2, 1])
            for role in ROLES:
                self.assertEqual(report["roles"][role]["complete"], bool(rows) and observed > KICK)
        self.assertEqual(view[KEY].members[0][0], player)


class EventTests(unittest.TestCase):
    def test_counts_are_independent_of_epa_and_missing_identity(self):
        plays = [
            event(epa=""),
            event(2, sack="1", receiver_player_id=""),
            event(
                3,
                play_type="run",
                qb_scramble="1",
                rush_attempt="1",
                pass_attempt="0",
                passer_player_id="",
                rusher_player_id=RUNNER,
                receiver_player_id="",
            ),
            event(4, passer_player_id=""),
            event(5, qb_spike="1"),
            event(6, two_point_attempt="1"),
            event(7, qb_kneel="1"),
            event(8, qb_spike="NA"),
            event(9, aborted_play="1"),
        ]
        first = {KEY: Cell(KICK, ((PASSER, "1"),))}
        second = {KEY: Cell(KICK, ((RUNNER, "2"),))}
        result = support.compare(SIDES, first, second, support.events(plays, SIDES))
        self.assertEqual(result["flagged"], 6)
        self.assertEqual(result["paired_events"], dict(lost=2, gained=1, unresolved=3))
        self.assertEqual(result["original"]["events"]["listed"], 2)
        self.assertEqual(result["later"]["events"]["other"], 2)
        self.assertEqual(
            result,
            support.compare(
                SIDES,
                first,
                second,
                support.events([dict(r, epa="100") for r in reversed(plays)], SIDES),
            ),
        )

    def test_ambiguous_or_inconsistent_events(self):
        with self.assertRaisesRegex(ValueError, "duplicate play"):
            support.events([event(), event()], SIDES)
        with self.assertRaisesRegex(ValueError, "teams"):
            support.events([event(defteam="DAL")], SIDES)
        counts, unknown, conflicts = support.events(
            [event(), event(2, posteam="TB", defteam="ATL"), event(3, qb_dropback="")], SIDES
        )
        self.assertEqual(conflicts, 2)
        self.assertEqual(counts[KEY[:2]], {None: 1})
        self.assertEqual(unknown[KEY[:2]], 1)
        view = {KEY: Cell(KICK, ((PASSER, "1"),))}
        self.assertEqual(
            support.support([SIDE], view, {KEY[:2]: Counter({PASSER: 1})}, unknown)["share_bounds"],
            [0, 1],
        )

    def test_bounds_agree_with_explicit_unresolved_completions(self):
        keys = [(s.team_id, s.game_id) for s in SIDES]
        view = {(*key, "QB"): Cell(KICK, ((str(i), "id"),)) for i, key in enumerate(keys)}
        for a, b in product(range(3), repeat=2):
            # One guaranteed match on the first side, two known nonmatches on the second.
            counts = {keys[0]: Counter({"0": 1, None: a}), keys[1]: Counter({"other": 2, None: b})}
            summary = support.support(SIDES, view, counts, Counter())
            possible = [
                ((1 + sum(bits[:a])) / (1 + a) + sum(bits[a:]) / (2 + b)) / 2
                for bits in product([0, 1], repeat=a + b)
            ]
            self.assertEqual(summary["share_bounds"], [min(possible), max(possible)])
        missing = {key: replace(cell, issues=("invalid",)) for key, cell in view.items()}
        self.assertEqual(support.support(SIDES, missing, counts, Counter())["share_bounds"], [0, 1])

    def test_pit_crosswalk_requires_both_directions_and_role(self):
        valid = roster(team="PIT", position="NT")
        self.assertEqual(check_roster("123", [valid]), "later_candidate_only")
        for rows, reason in [
            (None, "roster_unavailable"),
            ([], "no_roster_link"),
            ([dict(valid, gsis_id="")], "invalid_roster_gsis"),
            ([valid, dict(valid, gsis_id=RUNNER)], "ambiguous_gsis"),
            ([valid, dict(valid, espn_id="222")], "ambiguous_espn"),
            ([dict(valid, team="CAR")], "team_conflict"),
            ([dict(valid, position="QB")], "position_conflict"),
        ]:
            self.assertEqual(check_roster("123", rows), reason)
