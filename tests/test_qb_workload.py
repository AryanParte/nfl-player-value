"""Synthetic exposure bounds. Never access the study evidence during tests."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from itertools import product
from unittest import TestCase

from nfl_value.benchmarks import CompletedTeamGame
from nfl_value.eligibility import qualify
from scripts import qb_workload as qb
from scripts.qb_bounds_study import summarize
from test_baseline import play
from test_eligibility import season, VALIDATED

PLAYER = "00-0000001"
CUTOFF = datetime(2026, 12, 1, tzinfo=timezone.utc)


def fixture():
    games, plays, roster, observations = [], [], [], []
    for week in (1, 2, 4, 5):
        for i in (2, 3):
            p = play(2026, week, i)
            team = p["offense_team"]
            kickoff = datetime.fromisoformat(p["scheduled_kickoff"])
            games.append(
                CompletedTeamGame(p["game_id"], team, kickoff, kickoff + timedelta(hours=3), "REG")
            )
            if week == 2 and i == 2:
                p["actors"]["dropback"] = "00-0000005"
            p["actors"]["target"] = None
            plays.append(p)
            player = p["actors"]["dropback"]
            observations.append(
                dict(
                    player_id=player,
                    season=2026,
                    week=week,
                    team=team,
                    game_type="REG",
                    issues=[],
                    source_position_role="QB",
                )
            )
            roster.append(
                dict(
                    player_id=player,
                    game_id=p["game_id"],
                    team=team,
                    source_position_role="QB",
                    issues=[],
                    observed_offensive_participation=True,
                    offensive_opportunities={"observed": {"dropback_or_rush_plays": 1}},
                )
            )
    return (
        dict(
            plays=plays,
            provenance={"season": 2026},
            schema_version=1,
            opportunity_policy="observed-offensive-pass-run-v1",
        ),
        dict(player_games=roster, roster_observations=observations),
        games,
    )


class BoundsTests(TestCase):
    def test_threshold_agrees_with_existing_rule(self):
        for g, m in product(range(1, 18), qb.GRID):
            q = qualify(season(counts=[20] * g), VALIDATED, historical_threshold_multiplier=m)
            self.assertEqual(qb.threshold(g, m), q.minimum_opportunities)
        self.assertEqual(qb.threshold(3, 1.25), 63)
        self.assertEqual(qb.threshold(5, 0.75), 53)

    def test_extrema_against_exhaustive_choices(self):
        for h, u, extra in [(1, 70, 0), (2, 49, 1), (3, 50, 0), (4, 54, 3), (5, 80, 0)]:
            for optional in [[], [0], [1, 8, 3], [0, 42, 1, 19]]:
                result = qb.envelope(h, u, extra, optional)
                for m in qb.GRID:
                    possibilities = []
                    for use in product([0, 1], repeat=len(optional)):
                        g = h + sum(use)
                        threshold = qb.threshold(g, m)
                        upper = u + extra + sum(x * y for x, y in zip(optional, use, strict=True))
                        possibilities.extend(
                            [h >= 3 and u >= threshold, g >= 3 and upper >= threshold]
                        )
                    expected = (
                        "clears"
                        if all(possibilities)
                        else "short"
                        if not any(possibilities)
                        else "unresolved"
                    )
                    self.assertEqual(result["grid"][str(m)]["state"], expected)

    def test_stints_and_simultaneous_alternatives(self):
        _, _, games = fixture()
        schedule = {(g.game_id, g.team_id): g for g in games}
        first, other, third, fourth, *_ = schedule
        unknown = Counter({first: 5, other: 70, third: 4, fourth: 7})
        self.assertEqual(qb.slots(schedule, {first}, unknown), (7, 0, 0))
        self.assertEqual(qb.slots(schedule, {first}, unknown, {"BUF"}), (4, 0, 0))
        self.assertEqual(qb.slots(schedule, {first, fourth}, unknown), (0, 0))
        with self.assertRaisesRegex(ValueError, "incompatible"):
            qb.slots(schedule, {first, other}, unknown)
        with self.assertRaisesRegex(ValueError, "incompatible"):
            qb.slots(schedule, {first, fourth}, unknown, {"BUF"})

    def test_independent_curve_matches_all_sides_and_skipped_slots(self):
        _, _, games = fixture()
        schedule = {(g.game_id, g.team_id): g for g in games}
        sides = list(schedule)
        ambiguous = Counter(dict(zip(sides, [2, 99, 1, 5, 8, 2, 0, 0], strict=True)))
        for teams in (None, {"BUF"}):
            allowed = [k for k in sides if teams is None or k[1] in teams]
            required = {sides[0]}
            expected = {}
            for flags in product((False, True), repeat=len(allowed)):
                chosen = {k for k, flag in zip(allowed, flags, strict=True) if flag}
                g = len(chosen)
                if not required <= chosen or len({schedule[k].kickoff for k in chosen}) != g:
                    continue
                expected[g] = max(expected.get(g, 0), sum(ambiguous[k] for k in chosen))
            options = qb.slots(schedule, required, ambiguous, teams)
            actual = qb.allowance_curve(schedule, required, ambiguous, teams, options)
            self.assertEqual(actual, expected)
            with self.assertRaisesRegex(ValueError, "sorted"):
                qb.allowance_curve(schedule, required, ambiguous, teams, (8, 4, 0))
        with self.assertRaisesRegex(ValueError, "multiple"):
            qb.allowance_curve(schedule, set(sides[:2]), ambiguous, None, ())

    def test_exact_game_count_can_leave_a_middle_band_unknown(self):
        info = qb.conditional(
            {2: 0, 3: 10, 4: 10, 5: 10}, 2, 45, lambda g: qb.threshold(g, 1.0), "unresolved"
        )
        self.assertEqual(info["needed"], "may_need_game_evidence")
        self.assertEqual(
            info["ranges"],
            [
                dict(first=2, last=2, state="short"),
                dict(first=3, last=3, state="unresolved"),
                dict(first=4, last=5, state="short"),
            ],
        )

    def test_known_game_decisions_and_contradictions(self):
        def analyze(known, state="unresolved"):
            return qb.conditional({3: 0, 4: 0}, 3, 55, lambda g: qb.threshold(g, 1), state, known)

        known = dict(completed_team_games=3, participation_qualified=True)
        result = analyze(known)
        self.assertEqual(result["needed"], "game_count_decides")
        self.assertEqual([r["state"] for r in result["ranges"]], ["clears", "short"])
        for g in (4, 5):
            with self.assertRaisesRegex(ValueError, "exposure"):
                analyze(dict(known, completed_team_games=g))
        with self.assertRaisesRegex(ValueError, "envelope"):
            analyze(known, "short")

    def test_summary_splits_role_concerns_and_verified_players(self):
        ledger, evidence, games = fixture()
        evidence["roster_observations"][-2]["source_position_role"] = "WR"
        report = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)
        summary = summarize(report)
        self.assertNotIn("rows", summary)
        counts = summary["groups"]["unproven"]["requirements"]["league"]["1.0"]
        self.assertEqual(counts, {"role_or_identity_unresolved": 1, "already_bounded": 1})
        self.assertEqual(summary["groups"]["proven"]["players"], 1)

    def test_only_exact_finishes_can_prove_overlap(self):
        _, _, games = fixture()
        a, b = games[0], games[2]
        finish = b.kickoff + timedelta(minutes=5)
        required = {(g.game_id, g.team_id) for g in (a, b)}
        for kind in ("observed_by", "exact"):
            first = replace(a, completed_at=finish, completion_time_kind=kind)
            schedule = {(g.game_id, g.team_id): g for g in (first, b)}
            if kind == "observed_by":
                self.assertEqual(qb.slots(schedule, required, Counter()), ())
            else:
                with self.assertRaisesRegex(ValueError, "overlapping"):
                    qb.slots(schedule, required, Counter())

    def test_late_observation_and_trade_keep_denominator_unknown(self):
        ledger, evidence, games = fixture()
        row = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)["rows"]["00-0000005"]
        self.assertFalse(row["previous_proof"])
        self.assertEqual(
            (row["mandatory_games"], row["scenarios"]["listed_teams"]["maximum_games"]), (1, 4)
        )
        # A second listed team on the bye gives no evidence of another game.
        evidence["roster_observations"].append(
            dict(evidence["roster_observations"][0], week=3, team="NYJ")
        )
        row = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)["rows"][PLAYER]
        self.assertFalse(row["previous_proof"])
        self.assertIn("no_single_team_in_window", row["previous_reasons"])
        self.assertEqual(row["scenarios"]["listed_teams"]["maximum_games"], 4)

    def test_appearance_is_not_a_team_stint(self):
        ledger, evidence, games = fixture()
        report = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)
        self.assertEqual(report["games"], 4)
        player = report["rows"][PLAYER]
        self.assertFalse(player["previous_proof"])
        self.assertEqual(player["mandatory_games"], 3)
        self.assertEqual(player["scenarios"]["league"]["maximum_games"], 4)
        self.assertEqual(player["scenarios"]["league"]["grid"]["1.0"]["state"], "short")
        self.assertTrue(report["rows"]["00-0000002"]["previous_proof"])

    def test_scramble_target_and_uncertain_counts(self):
        ledger, evidence, games = fixture()
        p = ledger["plays"][0]
        p["event_kind"] = "scramble"
        p["actors"].update(rusher=PLAYER, target=PLAYER)
        ledger["plays"].append(dict(p, play_id=92, issues=["ambiguous"]))
        ledger["plays"].append(
            dict(p, play_id=93, issues=["missing"], context_outcome_complete=False)
        )
        result = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)["rows"][PLAYER]
        self.assertEqual(result["dropbacks"], 3)
        self.assertEqual(result["observed"], 3)
        self.assertEqual(result["uncertain_in_mandatory_games"], 2)
        p["event_kind"] = "non_dropback_run"
        p["actors"]["dropback"] = None
        result = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)["rows"][PLAYER]
        self.assertEqual(result["dropbacks"], 2)
        self.assertEqual(result["observed"], 3)

    def test_outcomes_and_later_games_do_not_determine_membership(self):
        ledger, evidence, games = fixture()
        before = qb.analyze(ledger, evidence, games, 2026, 4, CUTOFF)
        for p in ledger["plays"]:
            p["offense_epa"] = -500.0
        evidence["roster_observations"][-2]["source_position_role"] = "WR"
        self.assertEqual(qb.analyze(ledger, evidence, games, 2026, 4, CUTOFF), before)
        self.assertEqual(
            qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)["rows"][PLAYER]["status"],
            "role_or_identity_unresolved",
        )

    def test_target_only_confirms_played_game_without_an_extra_qb_opportunity(self):
        ledger, evidence, games = fixture()
        # Substitute in week 2 throws to the focal QB.
        ledger["plays"][2]["actors"]["target"] = PLAYER
        evidence["player_games"].append(
            dict(
                evidence["player_games"][0],
                game_id=ledger["plays"][2]["game_id"],
                offensive_opportunities={"observed": {"dropback_or_rush_plays": 0}},
            )
        )
        evidence["roster_observations"].append(dict(evidence["roster_observations"][0], week=2))
        row = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)["rows"][PLAYER]
        self.assertEqual((row["mandatory_games"], row["observed"]), (4, 3))
        self.assertTrue(row["previous_proof"])

    def test_clean_observation_with_missing_weekly_role_stays_unknown(self):
        ledger, evidence, games = fixture()
        evidence["player_games"][0].update(
            issues=["missing_roster_record"], source_position_role=None
        )
        result = qb.analyze(ledger, evidence, games, 2026, 5, CUTOFF)
        self.assertEqual(result["rows"][PLAYER]["status"], "role_or_identity_unresolved")

    def test_nested_and_proof_contradictions_stop_report(self):
        short = qb.envelope(3, 2, 0, [])
        clear = qb.envelope(3, 100, 0, [])
        with self.assertRaisesRegex(ValueError, "nested"):
            qb.check_proof(
                {"denominator_complete": False}, {"league": short, "listed_teams": clear}
            )
        proof = dict(
            denominator_complete=True,
            qualification_grid={
                "0.75": dict(
                    completed_team_games=3, minimum_opportunities=38, participation_qualified=True
                )
            },
        )
        with self.assertRaisesRegex(ValueError, "contradicts"):
            qb.check_proof(proof, {"league": short, "listed_teams": short})

    def test_invalid_sources_fail_closed(self):
        source = fixture()
        for change in ("duplicate", "cutoff", "role", "coverage", "identity"):
            ledger, evidence, games = deepcopy(source)
            cutoff = CUTOFF
            if change == "duplicate":
                ledger["plays"].append(ledger["plays"][0])
            elif change == "cutoff":
                cutoff = datetime(2026, 9, 2, tzinfo=timezone.utc)
            elif change == "coverage":
                ledger["plays"].pop()
            elif change == "identity":
                ledger["plays"][0]["actors"]["dropback"] = "incorrect"
            else:
                evidence["player_games"].pop()
            with self.assertRaises(ValueError):
                qb.analyze(ledger, evidence, games, 2026, 5, cutoff)
