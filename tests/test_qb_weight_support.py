"""Analytical weight checks on two teams, never an NFL score."""

from collections import Counter
from fractions import Fraction
from itertools import combinations
import unittest

from scripts.qb_weight_support import distances, partition, roles, tv

A = ("ATL", "game")
B = ("TB", "game")
FIRST = {A: "a", B: "b"}
COUNTS = {A: Counter(a=3, x=1), B: Counter(y=1)}


def roster(p, position="QB"):
    return dict(gsis_id=p, team="ATL" if p in "ax" else "TB", position=position)


class WeightTests(unittest.TestCase):
    def test_unequal_work_and_an_unseen_listing(self):
        result = distances(FIRST, COUNTS)
        self.assertEqual(result["first_without_exposure"], 1)
        self.assertEqual(
            result["tv_from_first"],
            dict(equal_positive="2/3", opportunity="1/2", within_side="5/8"),
        )
        self.assertEqual(result["tv_within_to_opportunity"], "3/10")
        breakdown, mean = partition(FIRST, COUNTS)
        self.assertEqual(mean, Fraction(3, 8))
        self.assertEqual(breakdown["mixed"]["other"], 1)
        self.assertEqual(breakdown["only_other"]["other"], 1)
        self.assertEqual(
            distances(FIRST, {A: Counter(x=1), B: Counter(y=2)})["tv_from_first"]["opportunity"],
            "1",
        )

    def test_all_binary_rate_patterns_attain_the_bound(self):
        p = dict(a=Fraction(1, 2), b=Fraction(1, 2))
        q = dict(a=Fraction(3, 5), x=Fraction(1, 5), y=Fraction(1, 5))
        shifts = [
            abs(sum(p.get(i, 0) - q.get(i, 0) for i in group))
            for k in range(5)
            for group in combinations("abxy", k)
        ]
        self.assertEqual(Fraction(tv(p, q)), max(shifts))
        with self.assertRaises(ValueError):
            tv(p, {"a": Fraction(2)})

    def test_no_silent_drops(self):
        for groups in [
            {A: Counter(x=1)},
            {A: Counter(), B: Counter(y=1)},
            {A: Counter({None: 1}), B: Counter(y=1)},
        ]:
            with self.assertRaises(ValueError):
                distances(FIRST, groups)

    def test_crosswalk_keeps_first_unit_and_refuses_missing_or_conflicting_records(self):
        rows = [roster(p) for p in "aby"] + [roster("x", "WR")]
        counts, issue, qb = roles(FIRST, COUNTS, rows)
        self.assertIsNone(issue)
        self.assertEqual(counts["events"]["non_qb"], 1)
        self.assertEqual(qb["opportunities"], 4)
        self.assertEqual(qb["first_without_exposure"], 1)
        for records, reason in [
            (rows[:-1], "unresolved_identity"),
            (rows + [roster("x")], "unresolved_identity"),
            (rows + [dict(roster("a"), team="TB")], "unresolved_identity"),
            ([roster("a", "RB"), *rows[1:]], "unsupported_listing"),
            ([*rows[:2], roster("y", "WR"), rows[-1]], "empty_side"),
        ]:
            _, issue, qb = roles(FIRST, COUNTS, records)
            self.assertEqual(issue, reason)
            self.assertIsNone(qb)
