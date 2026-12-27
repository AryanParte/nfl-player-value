"""Exercise the indexed hourly scan against a whole-history selector."""

from datetime import timedelta
import unittest

import numpy as np

from scripts import chart_hourly, chart_timing
from test_pregame_inputs import game, chart


class HourlyTests(unittest.TestCase):
    def test_strict_boundary_missing_offense_and_team_scoping(self):
        a, b = game(), game("TB")
        c = game(game_id="2026_02_ATL_KC", kickoff="2026-09-20T17:00:00+00:00")

        def rows(g, age):
            return chart(g.team_id, dt=(g.kickoff - timedelta(hours=age)).isoformat(), defense=16)

        partial = [r for r in rows(a, 31) if r["pos_grp_id"] != "21"]
        history = partial + rows(a, 49) + rows(a, 24) + rows(a, 0) + rows(b, 72) + rows(c, 72.5)
        index = chart_hourly.SnapshotIndex(reversed(history))
        for lag in range(49):
            expected = chart_timing.chart([a, b, c], history, lag)
            self.assertEqual(index.select([a, b, c], lag), expected)
            self.assertEqual(
                "missing_formation" in expected["ATL", a.game_id, "QB"].issues, 24 <= lag < 31
            )
            self.assertEqual(expected["ATL", c.game_id, "QB"].issues, ("stale_snapshot",))
            self.assertFalse(expected["TB", b.game_id, "QB"].issues)

    def test_overlap_distinguishes_distinct_and_simultaneous_reversals(self):
        old = np.array([1.0, 2.0, 3.0])
        both = [
            chart_hourly.decisions(old, np.array(x)) for x in ([2.0, 1.0, 3.0], [1.0, 3.0, 2.0])
        ]
        result = chart_hourly.overlap(both + both[:1])
        self.assertEqual(result["pairs"], dict(any=2, every=0, max_at_one_hour=1))
        self.assertEqual(result["signed"]["any"], 0)
        near = chart_hourly.decisions(old, np.array([-1.0, -1.0 + 1e-10, 0.0]))
        self.assertEqual(near["pairs_ties"], {0})
        self.assertEqual(near["signed"], {0, 1})
        self.assertEqual(near["signed_ties"], {2})
        with self.assertRaises(ValueError):
            chart_hourly.overlap([])
        with self.assertRaises(ValueError):
            chart_hourly.classify([np.nan])
