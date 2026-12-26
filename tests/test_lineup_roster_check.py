"""Weekly link disagreement tests using synthetic IDs."""

from unittest import TestCase

from scripts import lineup_roster_check as diagnosis

GAME = "2025_02_BUF_NYJ"


def observation(player, team="BUF", week=2, position="OL"):
    return dict(
        season=2025,
        game_type="REG",
        player_id=player,
        team=team,
        week=week,
        primary_position=position,
    )


class RosterTests(TestCase):
    def test_unrelated_weeks_multiple_links_and_primary_role(self):
        rows = [
            observation("a", week=3),
            observation("b", "NYJ"),
            observation("c", "KC"),
            observation("d"),
            observation("d", "NYJ"),
            observation("e", position="QB"),
        ]
        roster = diagnosis.index(rows)
        for player, kind in zip(
            "abcde", ("absent", "opponent", "other_team", "multiple", "same_team"), strict=True
        ):
            self.assertEqual(diagnosis.listing(roster, player, GAME, "BUF"), (kind, player == "e"))
        with self.assertRaisesRegex(ValueError, "season"):
            diagnosis.index([dict(rows[0], season=2026)])

    def test_common_identity_intersection_and_cluster_counts(self):
        roster = diagnosis.index(
            [observation(i) for i in range(1, 12)] + [observation(12, position="QB")]
        )
        rows = [(GAME, "BUF", 12, list(range(1, 12))), (GAME, "BUF", 12, list(range(2, 12)) + [13])]
        result = diagnosis.tabulate(roster, rows, offense=True)
        self.assertEqual(result["common_within_disputed_player_games"], {"same_team": 10})
        self.assertEqual(result["disputed_lineup_links"], {"same_team": 21, "absent": 1})
        self.assertEqual(result["disputed_actor_links"], {"same_team": 2})
        self.assertIn(
            dict(
                rule="no_listed_qb",
                status="disagrees",
                flag=True,
                checks=2,
                player_games=1,
                team_games=1,
            ),
            result["cells"],
        )
        with self.assertRaisesRegex(ValueError, "nonunique"):
            diagnosis.tabulate(roster, [(GAME, "BUF", 12, [1] * 11)], offense=True)

    def test_agreeing_actor_can_have_bad_teammate_link(self):
        roster = diagnosis.index([observation(1, position="QB")])
        result = diagnosis.tabulate(roster, [(GAME, "BUF", 1, list(range(1, 12)))], offense=True)
        self.assertEqual(
            {r["rule"]: r["flag"] for r in result["cells"]},
            {"team_link": True, "no_listed_qb": False},
        )
        self.assertFalse(result["disputed_actor_links"])
