"""Offline controls for season-level team connectivity and benchmark sensitivity."""

from collections import Counter
from datetime import timedelta
from fractions import Fraction
from itertools import combinations, product
import unittest

from scripts import qb_season_graph as graph
from scripts import qb_season_evidence as links
from scripts.chart_timing import Cell
from scripts.qb_season_links import confirm
from test_readiness import full_schedule
from test_offensive_inputs import end_play
from scripts.pregame_pairs import Side
from test_pregame_evidence import KICK
from test_roster_inputs import PASSER, RECEIVER, roster

TEAMS = {"ATL", "TB", "NE", "NYJ"}


class WindowTests(unittest.TestCase):
    def test_all_games_required_and_both_feeds_after_kickoff(self):
        schedule = {}
        rows = []
        for g in full_schedule():
            week = int(g["week"])
            gid = g["game_id"]
            gtime = KICK + timedelta(days=7 * (week - 16))
            schedule[gid] = dict(
                week=week,
                season_type="REG",
                scheduled_kickoff=gtime.isoformat(),
                away_team=g["away_team"],
                home_team=g["home_team"],
                away_score=0,
                home_score=0,
            )
            if week <= 16:
                rows.append(
                    dict(
                        end_play(),
                        game_id=gid,
                        away_team=g["away_team"],
                        home_team=g["home_team"],
                        total_away_score="0",
                        total_home_score="0",
                    )
                )
        late = KICK + timedelta(hours=6)
        sides, games = confirm(schedule, rows, late, late, late)
        self.assertEqual((len(sides), len(games)), (512, 256))
        for evidence, t1, t2 in ((rows[:-1], late, late), (rows, KICK, late), (rows, late, KICK)):
            with self.assertRaisesRegex(ValueError, "every due game"):
                confirm(schedule, evidence, late, t1, t2)
        del schedule[next(iter(schedule))]
        with self.assertRaisesRegex(ValueError, "incomplete season"):
            confirm(schedule, rows, late, late, late)


class TeamLinks(unittest.TestCase):
    def test_transitive_path_disconnect_and_leave_one_game(self):
        counts = {
            ("p", "ATL", "1"): 10,
            ("p", "TB", "2"): 2,
            ("p", "TB", "3"): 5,
            ("q", "TB", "2"): 4,
            ("q", "NE", "4"): 1,
            ("r", "NYJ", "4"): 3,
        }
        result = graph.describe(TEAMS, graph.links_from_counts(counts))
        self.assertEqual(result["size_histogram"], {"3": 1, "1": 1})
        self.assertEqual(
            (result["team_rank"], result["supported_team_pairs"], result["team_pairs"]), (2, 3, 6)
        )
        study = graph.stress(TEAMS, {"1", "2", "3", "4"}, counts)
        self.assertEqual(study["remove_game"], dict(deletions=4, rank_losses=3, worst_loss=1))
        self.assertEqual(study["remove_qb"], dict(deletions=3, rank_losses=2, worst_loss=1))
        self.assertEqual(study["team_specific_qb"]["components"], 4)

    def test_multiple_paths_and_empty_support(self):
        counts = {(p, t, p + t): 1 for t in TEAMS for p in ["p", "q"]}
        result = graph.stress(TEAMS, {k[2] for k in counts}, counts)
        self.assertEqual(result["remove_game"]["rank_losses"], 0)
        self.assertEqual(result["remove_qb"]["rank_losses"], 0)
        self.assertEqual(graph.describe(TEAMS, {"player": TEAMS})["team_rank"], 3)
        self.assertEqual(graph.describe(TEAMS, {})["components"], 4)
        self.assertIsNone(graph.stress(TEAMS, {"g"}, {})["remove_qb"]["worst_loss"])
        self.assertIn("block", graph.contrasts(TEAMS, {}, {}))
        with self.assertRaises(ValueError):
            graph.describe(TEAMS, {"p": {"DAL"}})
        with self.assertRaises(ValueError):
            graph.links_from_counts({("p", "ATL", "g"): 0})

    def test_exact_extrema_checked_by_fully_recomputing_cumulative_contrasts(self):
        # a and b share a group despite playing for different teams.
        counts = {
            ("a", "ATL", "1"): 2,
            ("a", "TB", "2"): 1,
            ("b", "TB", "2"): 3,
            ("d", "ATL", "1"): 4,
            ("c", "NE", "1"): 3,
        }
        workload = {"a": 3, "b": 3, "d": 4, "c": 3}
        result = graph.contrasts(TEAMS, counts, {"a": Fraction(1, 2)})
        self.assertEqual(result["missing_first_mass"], "1/2")
        extrema = []
        for dest in ["a", "c", "cold"]:
            totals = []
            for x, y, z in product([0, 1], repeat=3):
                shift = dict(a=x, b=x, d=x, c=y, cold=z)
                mean = Fraction(x + shift[dest], 2)
                totals.append({p: n * (shift[p] - mean) for p, n in workload.items()})
            extrema.append(
                (
                    sum(all(t[p] == 0 for t in totals) for p in workload),
                    sum(all(t[p] == t[q] for t in totals) for p, q in combinations(workload, 2)),
                )
            )
        for key, v in zip(
            ("invariant_totals", "invariant_pairs"), zip(*extrema, strict=True), strict=True
        ):
            self.assertEqual(result["first"][key], [min(v), max(v)])
        for name in ("equal_positive", "opportunity"):
            self.assertEqual(result[name], dict(invariant_totals=[0, 0], invariant_pairs=[1, 1]))

    def test_isolated_listing_and_missing_mass_are_distinct(self):
        counts = {("a", "ATL", "1"): 1, ("b", "ATL", "1"): 3}
        result = graph.contrasts(TEAMS, counts, {"a": Fraction(1, 2), "x": Fraction(1, 2)})
        self.assertEqual(result["isolated_listings"], 1)
        self.assertEqual(result["first"]["invariant_totals"], [0, 0])
        self.assertEqual(result["equal_positive"]["invariant_totals"], [2, 2])
        self.assertEqual(graph.contrasts(TEAMS, counts, {})["first"]["invariant_totals"], [0, 2])
        with self.assertRaises(ValueError):
            graph.contrasts(TEAMS, counts, {"a": Fraction(2)})


def game(week):
    return f"2026_{week:02}_ATL_TB"


def row(week, team, **changes):
    return roster(week=str(week), season="2026", team=team, **changes)


class EvidenceTests(unittest.TestCase):
    sides = [Side(t, game(w), KICK) for w in (1, 3) for t in ("ATL", "TB")]

    def join(self, rows):
        return links.roster(rows, self.sides, {"ATL", "TB"}, KICK)

    def test_bye_and_unused_roster_moves_cannot_join_teams(self):
        identity = self.join([row(1, "ATL"), row(2, "TB"), row(3, "ATL")])
        groups = {("ATL", game(1)): Counter({PASSER: 5}), ("TB", game(3)): Counter({None: 1})}
        view = {
            (s.team_id, s.game_id, "QB"): Cell(None, (), ("stale_snapshot",)) for s in self.sides
        }
        view["ATL", game(1), "QB"] = Cell(KICK, ((PASSER, "1"),))
        study = links.compare(self.sides, (groups, Counter(), 0), identity, view)
        self.assertEqual(study["roster_only"]["components"], 1)
        self.assertEqual(study["roster_movers_by_supported_teams"], {"one": 1})
        self.assertEqual(study["primary"]["components"], 2)
        self.assertEqual(study["minimum_components_with_unknowns"], 1)
        self.assertEqual(study["chart"]["supported_mass"], "1/4")
        self.assertEqual(study["contrasts"]["missing_first_mass"], "3/4")

    def test_second_team_requires_matching_week_role_and_stable_identity(self):
        groups = {("ATL", game(1)): Counter({PASSER: 4}), ("TB", game(3)): Counter({PASSER: 2})}
        for extra, label in [
            ([row(3, "TB")], "qb"),
            ([row(3, "ATL")], "unresolved_role"),
            ([row(3, "TB", position="WR")], "mixed_role"),
            ([row(3, "TB", espn_id="2")], "unresolved_role"),
            ([row(3, "TB"), row(3, "ATL")], "unresolved_role"),
            ([row(2, "TB", gsis_id=RECEIVER), row(3, "TB")], "unresolved_role"),
            ([row(3, "TB"), row(4, "ATL", espn_id="2")], "qb"),
        ]:
            identity = self.join([row(1, "ATL"), *extra])
            named, primary, disposition = links.actors(groups, identity["roles"])
            self.assertEqual(named.total(), 6)
            self.assertEqual(disposition["events"], {label: 6})
            self.assertEqual(sum(primary.values()), 6 if label == "qb" else 0)

    def test_unmatched_chart_and_non_qb_are_visible(self):
        who = self.join([row(1, "ATL"), row(3, "TB", gsis_id=RECEIVER, espn_id="2", position="WR")])
        groups = {("TB", game(3)): Counter({RECEIVER: 2})}
        _, primary, status = links.actors(groups, who["roles"])
        self.assertFalse(primary)
        self.assertEqual(status["events"], {"non_qb": 2})
        cell = Cell(KICK, ((PASSER, "42"),))
        listed, stats = links.chart_support(
            [self.sides[0]], {("ATL", game(1), "QB"): cell}, who, set()
        )
        self.assertFalse(listed)
        self.assertEqual(stats["cells"], {"secondary_mismatch": 1})
