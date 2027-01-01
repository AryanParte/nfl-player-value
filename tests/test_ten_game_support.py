"""Known answers for the frozen ten-game support study. No NFL downloads."""

from collections import Counter
from fractions import Fraction
from itertools import combinations, product
import unittest

from scripts import pregame_revisions as changes
from scripts import qb_group_shifts as shifts
from scripts import ten_game_support as study
from scripts.chart_timing import Cell, ROLES
from test_offensive_inputs import PASSER, RUNNER
from test_pregame_followup import SIDES, GID, KICK, KEY, event

A, B = ("A", "g"), ("B", "g")
FIRST = {A: "a", B: "b"}


class ShiftTests(unittest.TestCase):
    def test_all_binary_allocations_against_direct_play_means(self):
        # Team A rotates a and x. Team B uses y. Its listed QB b never plays.
        counts = {A: Counter(a=3, x=1), B: Counter(y=1)}
        out = shifts.analyze(FIRST, counts)
        self.assertEqual((out["groups"], out["isolated"]), (3, 1))
        workloads = {"a": 3, "x": 1, "y": 1}
        paths = []
        for home, away, cold in product([0, 1], repeat=3):
            rates = {"a": home, "x": home, "b": cold, "y": away}
            means = dict(
                first=Fraction(home + cold, 2),
                opportunity=Fraction(4 * home + away, 5),
                equal_positive=Fraction(2 * home + away, 3),
                within_side=Fraction(home + away, 2),
            )
            paths.append((rates, means))
        for name, result in out["benchmark_shifts"].items():
            moves = [abs(m["first"] - m[name]) for _, m in paths]
            self.assertEqual(Fraction(result["group_tv"]), max(moves))
            self.assertEqual(Fraction(result["cold_only"]), Fraction(1, 2))
            self.assertFalse(result["invariant"])
        for name, result in out["cumulative"].items():
            totals = [{p: n * (v[p] - m[name]) for p, n in workloads.items()} for v, m in paths]
            self.assertEqual(
                result["invariant_totals"], sum(all(t[p] == 0 for t in totals) for p in workloads)
            )
            self.assertEqual(
                result["invariant_pairs"],
                sum(all(t[p] == t[q] for t in totals) for p, q in combinations(workloads, 2)),
            )
            self.assertEqual(result["equal_workload_pairs"], 1)

    def test_within_team_rotation_can_move_player_weights_without_moving_team_mass(self):
        out = shifts.analyze(FIRST, {A: Counter(a=2, x=2), B: Counter(b=2)})
        split = out["benchmark_shifts"]["within_side"]
        self.assertEqual(split, dict(player_tv="1/4", group_tv="0", cold_only="0", invariant=True))
        for result in out["cumulative"].values():
            self.assertEqual(result["equal_workload_pairs"], 3)
            self.assertEqual(result["invariant_pairs"], 1)  # a vs x only
            self.assertEqual(result["invariant_totals"], 0)

    def test_unequal_workload_needs_common_benchmark_even_for_teammates(self):
        one = shifts.analyze({A: "a"}, {A: Counter(a=3, x=1)})
        two = shifts.analyze(FIRST, {A: Counter(a=3, x=1), B: Counter(b=4)})
        for name, result in one["cumulative"].items():
            self.assertEqual(result["invariant_totals"], 2)
            self.assertEqual(result["invariant_pairs"], 1)
            self.assertEqual(two["cumulative"][name]["invariant_pairs"], 0)

    def test_actor_and_listing_cannot_join_teams_silently(self):
        for p in ("x", "a"):
            with self.assertRaisesRegex(ValueError, "spans sides"):
                shifts.analyze(FIRST, {A: Counter(x=2), B: Counter({p: 1})})


class SupportTests(unittest.TestCase):
    def test_roster_and_link_gates_do_not_select_a_convenient_subset(self):
        listing = {A: "a", B: "b"}
        groups = {A: Counter(a=1, x=1), B: Counter(y=1)}
        roster = [
            dict(gsis_id=p, team=t, position="QB") for t, p in zip("AABB", "axby", strict=True)
        ]
        view = dict(listings=listing, events=(groups, Counter(), 0))
        self.assertIsNone(study.evaluate(view, roster)["block"])
        for rows, issue in [
            (None, "missing_roster"),
            (roster[:2] + roster[3:], "unresolved_identity"),
            (roster + [dict(roster[0], team="B")], "unresolved_identity"),
            ([roster[0], dict(roster[1], position="WR"), *roster[2:]], "non_qb_actor"),
        ]:
            outcome = study.evaluate(view, rows)
            self.assertEqual(outcome["block"], issue)
            self.assertNotIn("structural", outcome)
            self.assertEqual(outcome["all_actor_proxy"]["opportunities"], 3)
        for events, issue in [
            ((groups, Counter({B: 1}), 0), "ambiguous_events"),
            ((groups, Counter(), 1), "ambiguous_events"),
            (({A: Counter({None: 1}), B: groups[B]}, Counter(), 0), "ambiguous_events"),
            (({A: groups[A]}, Counter(), 0), "missing_exposure"),
            (({A: groups[A], B: Counter(x=1)}, Counter(), 0), "repeated_team_or_actor"),
        ]:
            self.assertEqual(study.evaluate(dict(view, events=events), roster), dict(block=issue))

    def test_actor_swap_preserves_counts_but_changes_both_links(self):
        old, counts = changes.index([event(), event(2, passer_player_id=RUNNER)], SIDES)
        new, other = changes.index([event(passer_player_id=RUNNER), event(2)], SIDES)
        self.assertEqual(counts, other)
        self.assertEqual(old[GID, 1], ("ATL", PASSER))
        self.assertEqual(
            changes.revisions(old, new),
            dict(added=0, removed=0, common=2, unchanged=0, changed_team=0, changed_actor=2),
        )
        moved, _ = changes.index(
            [event(posteam="TB", defteam="ATL"), event(3, passer_player_id=RUNNER)], SIDES
        )
        self.assertEqual(
            changes.revisions(old, moved),
            dict(added=1, removed=1, common=1, unchanged=0, changed_team=1, changed_actor=0),
        )

    def test_ambiguous_plays_remain_visible(self):
        rows = [
            event(),
            event(2, posteam="TB", defteam="ATL"),
            event(3, qb_spike="1"),
            event(4, passer_player_id=""),
            event(5, qb_dropback="NA"),
        ]
        links, (_, unknown, conflicts) = changes.index(iter(rows), SIDES)
        self.assertEqual(
            links, {(GID, 1): ("ATL", None), (GID, 2): ("TB", None), (GID, 4): ("ATL", None)}
        )
        self.assertEqual((unknown.total(), conflicts), (1, 2))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            changes.index([event(), event()], SIDES)

    def test_distinguish_completion_from_revision_and_retain_defensive_issues(self):
        chart = {
            (s.team_id, GID, role): Cell(KICK, ((PASSER, "1"),)) for s in SIDES for role in ROLES
        }
        later = chart.copy()
        later[KEY] = Cell(KICK, ((RUNNER, "2"),))
        later["TB", GID, "IDL"] = Cell(None, (), ("missing",))
        shared = dict(inventory={GID, "new", "lost", "pending"}, sides=SIDES)
        old = dict(**shared, games={GID, "lost"}, later=chart, links={("lost", 1): ("A", "a")})
        new = dict(**shared, games={GID, "new"}, later=later, links={("new", 1): ("B", "b")})
        result = changes.paired(old, new)
        self.assertEqual(result["shared_games"], [GID])
        for key, name in (("new_games", "new"), ("lost_games", "lost"), ("pending", "pending")):
            self.assertEqual(result[key], [name])
        self.assertFalse(any(result["shared_dropbacks"].values()))
        self.assertEqual(result["shared_charts"]["QB"], dict(same=1, changed=1, members_changed=1))
        self.assertEqual(
            result["shared_charts"]["IDL"],
            dict(same=1, lost=1, issues_changed=1, members_changed=1),
        )
        with self.assertRaisesRegex(ValueError, "cohort"):
            changes.paired(old, dict(new, inventory={GID}))
