"""Synthetic controls for pregame evidence, with no live release or football outcomes."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
import tempfile
import unittest
from unittest.mock import patch

from nfl_value.ingestion import SnapshotStore, Download, sha256
from scripts.chart_timing import Cell, ROLES
from scripts.pregame_evidence import lock, benchmark, distance
from scripts.pregame_pairs import ArchiveSources, Pair, Side, STORES, source_pair
from scripts.pregame_releases import acquire
from scripts.pregame_study import prospective
from test_pregame_inputs import chart
from test_ingestion import csv_gzip


KICK = datetime(2026, 12, 27, 18, tzinfo=timezone.utc)
GID = "2026_16_ATL_TB"
KEY = ("ATL", GID, "QB")
SIDE = Side("ATL", GID, KICK)


def pair(label="a", hours=4, age=10, kickoff=KICK):
    stamp = KICK - timedelta(hours=age)
    data = csv_gzip(
        [row for t in ("ATL", "TB") for row in chart(t, dt=stamp.isoformat(), defense=16)]
    )
    schedule = {GID: dict(week=16, gameday="2026-12-27", kickoff=kickoff, teams=("ATL", "TB"))}
    at = KICK - timedelta(hours=hours)
    return Pair(label, at, at, schedule, data, {"available": at.isoformat()})


class PregameTests(unittest.TestCase):
    def test_strict_publication_and_earlier_clock(self):
        old = pair()
        exact = replace(pair("late", 1), available=KICK)
        view, chosen = lock([SIDE], [exact, old])
        self.assertFalse(view[KEY].issues)
        self.assertEqual(chosen["ATL", GID], "a")
        self.assertEqual(lock([SIDE], [exact])[0][KEY].issues, ("no_pregame_pair",))
        newer = pair("new", 1, kickoff=KICK + timedelta(days=1))
        self.assertEqual(lock([SIDE], [old, newer])[0][KEY].issues, ("schedule_disagreement",))
        prior = pair("early", 12, kickoff=KICK - timedelta(hours=5))
        self.assertEqual(lock([SIDE], [prior, old])[0][KEY].issues, ("earlier_kickoff_crossed",))
        self.assertEqual(
            lock([replace(SIDE, kickoff=None)], [old])[0][KEY].issues, ("unknown_kickoff",)
        )
        with self.assertRaises(ValueError):
            lock([SIDE], [old, pair("b")])

    def test_latest_pair_never_repaired_using_an_older_capture(self):
        good = pair(age=72)
        self.assertFalse(lock([SIDE], [good])[0][KEY].issues)
        stale = pair("late", 2, 73)
        self.assertEqual(lock([SIDE], [good, stale])[0][KEY].issues, ("stale_snapshot",))
        future = pair("late", 2, 1)
        self.assertEqual(lock([SIDE], [good, future])[0][KEY].issues, ("snapshot_after_retrieval",))

    def test_saved_lock_cannot_relabel_missing_cells_or_replay_different_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SnapshotStore(tmp)
            a = prospective(pair(), store)
            self.assertEqual(prospective(pair(), store, expected=a["lock_sha256"]), a)
            self.assertTrue(a["roles"]["QB"]["complete"])
            self.assertFalse(
                a["completion_verified"] or a["ranking_ready"] or a["qualification_granted"]
            )
            with self.assertRaisesRegex(ValueError, "reproduce"):
                prospective(pair(age=73), store, expected=a["lock_sha256"])
            bad = prospective(pair(age=73), store)
            records = json.loads(store.read(bad["lock_sha256"], manifest=True))["rows"]
            self.assertEqual(len(records), len(ROLES) * 2)
            self.assertTrue(all(r["issues"] and not r["members"] for r in records))

    def test_irregular_team_weights_and_unknown_mass(self):
        games = [SIDE, Side("ATL", "2026_17_ATL_KC", KICK), Side("TB", GID, KICK)]

        def view(group):
            return {(g.team_id, g.game_id, "LB"): Cell(KICK, group) for g in games}

        original = view(("A", "B"))
        later = view(("A", "B"))
        later["ATL", GID, "LB"] = Cell(KICK, ("A", "C", "D"))
        later["TB", GID, "LB"] = Cell(None, (), ("stale_snapshot",))
        summary = benchmark(games, "LB", original, later)
        self.assertFalse(summary["complete"])
        self.assertEqual(summary["unresolved_mass"], 0.5)
        self.assertEqual(summary["agree"], 1)
        self.assertEqual(summary["disagree"], 1)
        self.assertAlmostEqual(summary["weighted_cell_tv"][0], 1 / 6)
        self.assertAlmostEqual(summary["weighted_cell_tv"][1], 2 / 3)
        with self.assertRaises(ValueError):
            distance(("a", "a"), ("b",))

    def test_aggregate_bound_can_be_sharp_or_cancel(self):
        a, b = (0.0,), (2.0,)
        self.assertEqual(distance(a, b), 1)
        sides = [SIDE, Side("TB", GID, KICK)]

        def assignment(x, y):
            return {("ATL", GID, "QB"): Cell(KICK, x), ("TB", GID, "QB"): Cell(KICK, y)}

        old = assignment(a, b)
        swapped = assignment(b, a)
        report = benchmark(sides, "QB", old, swapped)
        self.assertEqual(report["weighted_cell_tv"], [1.0, 1.0])
        self.assertEqual(
            sum(c.members[0] for c in old.values()), sum(c.members[0] for c in swapped.values())
        )
        bound = benchmark(sides, "QB", assignment(a, a), assignment(a, b))["weighted_cell_tv"][1]
        for n, m in [(3, 3), (1, 6)]:
            self.assertEqual(abs((n - m) * 1.0), abs(n - m) * 2 * bound)

    def test_wrong_download_or_member_and_incomplete_schedule_are_rejected(self):
        body = b"fixture"
        pin = sha256(body)
        key = f"{STORES[0]}/objects/{pin}"
        self.assertEqual(ArchiveSources({key: body}).read(pin), body)
        with self.assertRaisesRegex(ValueError, "hash"):
            ArchiveSources({key: b"changed"}).read(pin)
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("scripts.pregame_releases.fetch_public") as get,
        ):
            store = SnapshotStore(tmp)
            get.return_value = Download(body, KICK.isoformat(), {})
            with self.assertRaises(ValueError):
                acquire(store, "0" * 64)
            self.assertEqual(len(acquire(store, pin)), 64)
            self.assertEqual(acquire(store, pin), "already verified")
            self.assertEqual(get.call_count, 2)
        receipt = dict(
            source=dict(kind="schedules", season=2026),
            objects=dict(raw=pin),
            retrieval=dict(data=KICK.isoformat()),
            asset=dict(updated_at=KICK.isoformat()),
            code_revision="1" * 40,
            audit=dict(games={}),
        )
        with patch("scripts.pregame_pairs.replay", return_value=receipt):
            with self.assertRaisesRegex(ValueError, "incomplete regular season"):
                source_pair(None, ("s", "d"), "test")
