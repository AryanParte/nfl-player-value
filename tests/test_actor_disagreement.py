"""Synthetic exact-play checks for positive actor evidence."""

from unittest import TestCase
from unittest.mock import patch

from scripts import actor_disagreement as audit

GAME = "2025_04_BUF_NYJ"
QB = "00-0000001"
SECOND = "00-0000002"
A = "00-0000013"
B = "00-0000014"


def fixture():
    plays = []
    rich = []
    raw = []
    for n in (1, 2):
        play = dict(game_id=GAME, play_id=n, offense_team="BUF", defense_team="NYJ")
        rich.append(
            dict(
                play,
                offense_players=[QB, SECOND] if n == 1 else [SECOND],
                defense_players=[A] if n == 1 else [B],
            )
        )
        plays.append(
            dict(
                play,
                event_kind="sack" if n == 1 else "pass",
                issues=[],
                context_outcome_complete=True,
                actors=dict(dropback=QB, target=None, rusher=None),
            )
        )
        raw.append(
            dict(
                game_id=GAME,
                play_id=str(n),
                sack=str(int(n == 1)),
                interception=str(int(n == 2)),
                sack_player_id="",
                half_sack_1_player_id=A if n == 1 else "",
                half_sack_2_player_id=B if n == 1 else "",
                interception_player_id=B if n == 2 else "",
            )
        )
    return plays, rich, raw


class MatchedTests(TestCase):
    def test_qb_contradiction_and_off_ball_snaps(self):
        plays, rich, _ = fixture()
        prior = dict(
            player_games=dict(shared=1, direct_only=0, lineup_only=1),
            exact_actor_checks=dict(corroborated=1, identity_disagreement=1),
        )
        matched = audit.match(rich, plays)
        sides = {(GAME, "BUF"): {QB, SECOND}}
        result = audit.diagnose_qbs(matched, sides, prior)
        self.assertEqual(result["lineup_only_snap_counts"], {"2": 1})
        self.assertEqual(result["discrepancies_seen_elsewhere"], 1)
        self.assertEqual(result["by_cohort_qbs"]["1"], {"identity_disagreement": 1})
        self.assertEqual(result["by_event"]["pass"], {"identity_disagreement": 1})
        self.assertEqual(result["by_event"]["sack"], {"corroborated": 1})
        with self.assertRaisesRegex(ValueError, "original"):
            audit.diagnose_qbs(matched, sides, dict(prior, exact_actor_checks={}))

    def test_half_sacks_preserve_identity_and_event_units(self):
        plays, rich, raw = fixture()
        r = audit.diagnose_defense(audit.match(rich, plays), raw)
        self.assertEqual(
            r["sacks"],
            dict(
                flagged=1,
                identities=2,
                same_side=1,
                absent=1,
                discrepancies_seen_elsewhere=1,
                partial=1,
                supported_credit=0.5,
            ),
        )
        self.assertEqual(r["interceptions"]["full"], 1)
        self.assertEqual(r["interceptions"]["supported_credit"], 1)

    def test_unknowns_conflicts_and_wrong_side(self):
        plays, rich, raw = fixture()
        raw[0]["half_sack_2_player_id"] = A
        raw[1].update(sack="NA", interception_player_id=SECOND)
        r = audit.diagnose_defense(audit.match(rich, plays), raw)
        self.assertEqual(r["sacks"]["unresolved"], 1)
        self.assertEqual(r["sacks"]["unknown_flag"], 1)
        self.assertFalse(r["sacks"]["identities"])
        self.assertEqual(r["interceptions"]["wrong_side"], 1)
        self.assertEqual(r["interceptions"]["none"], 1)
        self.assertTrue(r["issues"])

    def test_no_missing_duplicate_or_misaligned_keys(self):
        plays, rich, raw = fixture()
        for rows in [rich + rich, rich[:1], [dict(rich[0], defense_team="KC"), rich[1]]]:
            with self.assertRaises(ValueError):
                audit.match(rows, plays)
        matched = audit.match(rich, plays)
        for bad in [raw[:1], raw + raw]:
            with self.assertRaises(ValueError):
                audit.diagnose_defense(matched, bad)
        with (
            patch.object(
                audit, "event_credits", return_value=({"sacks": {A: 0.5}, "interceptions": {}}, [])
            ),
            self.assertRaisesRegex(ValueError, "invalid event credit"),
        ):
            audit.diagnose_defense(matched, raw)
