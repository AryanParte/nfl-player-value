"""Offline workload and benchmark inputs for the paired synthetic QB study."""

from collections import Counter, defaultdict
from fractions import Fraction
import json

from nfl_value.ingestion import json_bytes, replay, sha256
from nfl_value.pregame_inputs import _rows
from nfl_value.source_audit import aware_time
from nfl_value.weekly_rosters import WEEKLY_ROSTER_COLUMNS
from scripts import chart_timing, pregame_followup, pregame_revisions
from scripts import qb_link_strength as strength
from scripts import qb_season_evidence as links
from scripts import qb_season_links as season
from scripts.qb_allocation_study import pinned

SEASON = "8bca8e84b78c9a1eef1415340aba0fcc08ea92e4e9867b512e0747d901a085f2"


def layout(counts, listing, sides):
    """One ordered cell per player/team/game. No outcome or qualification fields."""
    teams = defaultdict(set)
    for team, game in sides:
        if team in teams[game]:
            raise ValueError("duplicate team-game")
        teams[game].add(team)
    if not teams or any(len(v) != 2 for v in teams.values()):
        raise ValueError("expected two sides per game")
    observed = {(t, g) for _, t, g in counts}
    if observed != {(t, g) for g, pair in teams.items() for t in pair}:
        raise ValueError("uncovered or unexpected team-game")
    workload = Counter()
    cells = []
    for (qb, team, game), n in sorted(counts.items()):
        if not qb or type(n) is not int or n <= 0:
            raise ValueError("invalid QB workload")
        (opponent,) = teams[game] - {team}
        workload[qb] += n
        cells.append((qb, team, opponent, game, n))
    if (
        not listing.keys() <= workload.keys()
        or any(not isinstance(w, Fraction) or w <= 0 for w in listing.values())
        or sum(listing.values()) != 1
    ):
        raise ValueError("isolated or incomplete first-unit mass")
    weights = dict(
        first_unit={q: float(w) for q, w in listing.items()},
        equal_player={q: 1 / len(workload) for q in workload},
        opportunity_weighted={q: n / workload.total() for q, n in workload.items()},
    )
    return cells, weights


def recover(store):
    saved = json.loads(pinned("docs/audits/2026-12-30-qb-season-links.json", SEASON))
    if sha256(json_bytes(season.run(store))) != SEASON:
        raise ValueError("season audit changed")
    sources = saved["sources"]

    def rows(kind, fields):
        return _rows(store.read(sources[kind]["raw"]), fields)

    def observed(kind):
        return aware_time(sources[kind]["retrieval"]["data"])

    schedule = replay(store, sources["schedules"]["receipt"])["audit"]["games"]
    fields = pregame_followup.COLUMNS
    plays = [{k: r[k] for k in fields} for r in rows("pbp", fields)]
    sides, games = season.confirm(
        schedule, plays, aware_time(saved["game_cutoff"]), observed("schedules"), observed("pbp")
    )
    plays = [r for r in plays if r["game_id"] in games]
    linked, events = pregame_revisions.index(plays, sides)
    roster = links.roster(
        rows("weekly_rosters", WEEKLY_ROSTER_COLUMNS),
        sides,
        {s.team_id for s in sides},
        observed("weekly_rosters"),
    )
    named, counts, disposition = links.actors(events[0], roster["roles"])
    independent, issues = strength.aggregate(plays, linked, roster["roles"])
    excluded = {p for p, _, _ in named} - {p for p, _, _ in counts}
    chart = chart_timing.chart(
        sides, rows("depth_charts", {"pos_grp"}), observed=observed("depth_charts")
    )
    listing, audit = links.chart_support(sides, chart, roster, excluded)
    if (
        counts != independent
        or (len(games), len(sides), len(linked), len(listing)) != (240, 480, 17545, 49)
        or audit != saved["results"]["chart"]
        or audit["cells"] != {"supported": 480}
        or disposition["events"] != {"qb": 17516, "non_qb": 28}
        or sum(issues.values()) != 1
        or len({p for p, _, _ in counts}) != 80
    ):
        raise ValueError("frozen cohort failed reconciliation")
    return layout(counts, listing, [(s.team_id, s.game_id) for s in sides])
