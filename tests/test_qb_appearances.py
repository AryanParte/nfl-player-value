"""Synthetic QB workload and matched lineup examples, independent of live sources."""

from collections import Counter
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from scripts import qb_appearance_bounds as bounds, qb_appearances as events
from scripts import qb_appearance_study as study, qb_workload as qb
from test_qb_workload import PLAYER, CUTOFF, fixture

GAME = "2026_02_BUF_NYJ"
OLD = "2025_02_BUF_NYJ"
A = events.Appearance


def extra_row(**updates):
    row = dict(
        game_id=GAME,
        play_id="20",
        posteam="BUF",
        defteam="NYJ",
        season_type="REG",
        play_type="qb_kneel",
        qb_kneel="1",
        qb_spike="0",
        two_point_attempt="0",
        aborted_play="0",
        rusher_player_id=PLAYER,
        passer_player_id="NA",
    )
    row.update(updates)
    return row


def lineup(play=20):
    offense = [f"00-{i:07}" for i in range(1, 12)]
    defense = [f"00-{i:07}" for i in range(12, 23)]
    return dict(
        nflverse_game_id=OLD,
        play_id=str(play),
        possession_team="BUF",
        offense_players=";".join(offense),
        defense_players=";".join(defense),
        players_on_play=";".join(offense + defense),
        n_offense="11",
        n_defense="11",
    )


class EventTests(TestCase):
    def events(self, rows, modeled=None):
        return events.excluded_events(rows, {GAME}, modeled or set(), {(GAME, "BUF"): {PLAYER}})

    def test_allowed_events_share_one_game(self):
        spike = extra_row(
            qb_kneel="0",
            qb_spike="1",
            play_type="qb_spike",
            play_id="21",
            rusher_player_id="",
            passer_player_id=PLAYER,
        )
        conversion = dict(
            spike, qb_spike="0", two_point_attempt="1", play_type="pass", play_id="22"
        )
        result, rejected = self.events([extra_row(), spike, conversion])
        self.assertEqual([a.channel for a in result], ["kneel", "spike", "conversion"])
        self.assertEqual(rejected, {})
        self.assertEqual(events.game_sets(result), {PLAYER: {(GAME, "BUF")}})

    def test_bad_links_and_exclusions_never_support_participation(self):
        for change in [
            dict(rusher_player_id="NA"),
            dict(qb_spike="1"),
            dict(aborted_play="1"),
            dict(play_type="no_play"),
            dict(rusher_player_id="00-0000329"),
            dict(passer_player_id=PLAYER),
            dict(qb_spike="NA"),
        ]:
            result, rejected = self.events([extra_row(**change)])
            self.assertFalse(result)
            self.assertEqual(sum(rejected.values()), 1)
        self.assertEqual(
            self.events([extra_row(season_type="POST"), extra_row(game_id=OLD)]), ([], {})
        )
        self.assertEqual(
            events.qb_sides(
                {(PLAYER, GAME, "BUF"): dict(issues=["ambiguous"], source_position_role="QB")},
                {PLAYER},
            ),
            {},
        )

    def test_duplicate_overlap_missing_and_wrong_side(self):
        for rows, modeled in [
            ([extra_row(), extra_row()], set()),
            ([extra_row()], {(GAME, 20)}),
            ([], {(GAME, 20)}),
            ([extra_row(posteam="KC")], set()),
        ]:
            with self.assertRaises(ValueError):
                self.events(rows, modeled)

    def test_exact_lineup_and_mutually_exclusive_failure_reasons(self):
        extra = [A(OLD, n, "BUF", PLAYER, "kneel") for n in range(20, 24)]
        extra.append(A(OLD, 24, "BUF", "00-9999999", "kneel"))
        rows = [
            lineup(),
            dict(lineup(21), n_offense="10"),
            dict(lineup(22), possession_team="NYJ"),
            lineup(24),
        ]
        self.assertEqual(
            events.check_extras(extra, rows, {OLD})["kneel"],
            Counter(corroborated=1, invalid=1, wrong_side=1, identity_disagreement=1, missing=1),
        )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            events.check_extras(extra, rows + [lineup()], {OLD})

    def test_same_game_cannot_hide_exact_play_disagreement(self):
        rows = [
            dict(game_id=OLD, play_id=n, offense_team="BUF", defense_team="NYJ") for n in (20, 21)
        ]
        other = "00-0000002"
        absent = "00-8888888"
        rich = [
            dict(r, offense_players=[PLAYER, other] if i else [other], defense_players=[])
            for i, r in enumerate(rows)
        ]
        direct = [A(OLD, 20, "BUF", p, "modeled") for p in (PLAYER, absent)]
        report = events.paired(rows, {(OLD, "BUF"): {PLAYER, other, absent}}, direct, [], rich, [])
        self.assertEqual(report["player_games"], dict(shared=1, lineup_only=1, direct_only=1))
        self.assertEqual(report["exact_actor_checks"], dict(identity_disagreement=2))
        for bad in [rich[:1], rich + rich, [rich[0], dict(rich[1], offense_team="NYJ")]]:
            with self.assertRaises(ValueError):
                events.paired(rows, {}, direct, [], bad, [])

    def test_matched_history_uses_only_original_training_ids(self):
        ids = [f"synthetic-{i}" for i in range(131)]
        model = dict(
            input_reports=dict(defensive=study.LINEUPS, candidate=study.OFFENSE),
            plan=dict(train_through_week=10),
            split_games=dict(train=ids),
        )
        plays = [dict(game_id=ids[i % 131], week=10) for i in range(15803)]
        self.assertEqual(
            study.training_rows(plays + [dict(game_id="later", week=11)], model), plays
        )
        for bad in [
            plays[1:],
            plays + [dict(game_id="later", week=10)],
            [dict(game_id="swap", week=10)] + plays[1:],
        ]:
            with self.assertRaisesRegex(ValueError, "cohort changed"):
                study.training_rows(bad, model)

    def test_replay_guard_rejects_replaced_receipt(self):
        with patch.object(study, "AUDIT", "0" * 64), self.assertRaisesRegex(ValueError, "receipt"):
            study.verified_inputs()


class WorkloadTests(TestCase):
    def test_missing_appearance_without_credit_or_stint_inference(self):
        ledger, evidence, games = fixture()
        # The QB is listed in week 2 but a substitute took the modeled play.
        evidence["roster_observations"].append(dict(evidence["roster_observations"][0], week=2))
        evidence["player_games"].append(
            dict(
                evidence["player_games"][0],
                game_id=GAME,
                week=2,
                observed_offensive_participation=False,
                offensive_opportunities=None,
            )
        )
        # Restrict to weeks 1, 2 and 4, with 50 opportunities in two appearances.
        games = games[:6]
        ledger["plays"] = ledger["plays"][:6]
        ledger["plays"].extend(dict(ledger["plays"][0], play_id=i) for i in range(101, 149))
        prior = qb.analyze(ledger, evidence, games, 2026, 4, CUTOFF)
        source = [
            extra_row(game_id=p["game_id"], play_id=str(p["play_id"]), qb_kneel="0")
            for p in ledger["plays"]
        ]
        source.extend([extra_row(), extra_row(play_id="21")])
        original = deepcopy((ledger, evidence, prior))
        report, *_ = bounds.study(ledger, evidence, games, CUTOFF, prior, source)
        self.assertEqual(report["counts"]["extra_player_games"], 1)
        self.assertEqual(report["counts"]["newly_three"], 1)
        self.assertEqual(report["counts"]["new_single_team_candidates"], 1)
        self.assertEqual(
            report["unproven_transitions"]["league"]["1.0"]["may_need_game_evidence->clears"], 1
        )
        self.assertEqual(report["dropbacks"], prior["dropbacks"])
        self.assertEqual(prior["rows"][PLAYER]["observed"], 50)
        self.assertEqual((ledger, evidence, prior), original)

    def test_reversal_at_one_fixed_count_fails_even_when_overall_unresolved(self):
        old = dict(
            ranges=[dict(first=1, last=2, state="short"), dict(first=3, last=4, state="unresolved")]
        )
        for first in [0, 2]:
            bad = dict(ranges=[dict(first=first, last=4, state="unresolved")])
            with self.assertRaises(ValueError):
                bounds.verify_nested(old, bad)
