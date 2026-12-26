"""Outer bounds on the provisional QB workload rule. No points or admissions."""

from collections import Counter, defaultdict
from itertools import accumulate

from nfl_value.baseline import actor_features, prepare_plays
from nfl_value.benchmarks import validate_player_id
from nfl_value.contrast_cohorts import exposure_diagnostic, make_cohorts
from nfl_value.source_audit import aware_time
from scripts.qb_game_counts import allowance_curve, conditional

GRID = (0.75, 1.0, 1.25)
SCENARIOS = ("league", "listed_teams")


def threshold(games, multiplier):
    """Integer quarter units, with one ceiling after applying the multiplier."""
    if (
        type(games) is not int
        or games < 0
        or multiplier not in GRID
        or isinstance(multiplier, bool)
    ):
        raise ValueError("invalid games or multiplier")
    return (max(50, 14 * games) * int(4 * multiplier) + 3) // 4


def envelope(played, observed, uncertain, optional):
    optional = tuple(optional)
    if any(type(x) is not int or x < 0 for x in (played, observed, uncertain, *optional)):
        raise ValueError("counts must be nonnegative integers")
    if played == 0 and (observed or uncertain):
        raise ValueError("mandatory opportunities need a game")
    upper = list(accumulate(sorted(optional, reverse=True), initial=observed + uncertain))
    result = {}
    for m in GRID:
        worst = observed - threshold(played + len(optional), m)
        best = max(
            (u - threshold(played + k, m) for k, u in enumerate(upper) if played + k >= 3),
            default=None,
        )
        if played >= 3 and worst >= 0:
            state = "clears"
        elif best is None or best < 0:
            state = "short"
        else:
            state = "unresolved"
        result[str(m)] = dict(state=state, best_margin=best, minimum_workload_margin=worst)
    return dict(maximum_games=played + len(optional), grid=result)


def slots(schedule, mandatory, ambiguous, teams=None):
    """A required side displaces every other option at that kickoff."""
    occupied = {}
    for key in mandatory:
        game = schedule[key]
        if game.kickoff in occupied or (teams is not None and game.team_id not in teams):
            raise ValueError("incompatible mandatory appearances")
        occupied[game.kickoff] = game
    ordered = sorted(occupied.values(), key=lambda g: g.kickoff)
    if any(
        a.completion_time_kind == "exact" and a.completed_at > b.kickoff
        for a, b in zip(ordered, ordered[1:])
    ):
        raise ValueError("overlapping mandatory appearances")
    optional = defaultdict(int)
    for key, game in schedule.items():
        if game.kickoff not in occupied and (teams is None or game.team_id in teams):
            optional[game.kickoff] = max(optional[game.kickoff], ambiguous[key])
    return tuple(sorted(optional.values(), reverse=True))


def check_proof(proof, scenarios):
    for m in GRID:
        key = str(m)
        states = [scenarios[s]["grid"][key]["state"] for s in SCENARIOS]
        if states[0] != "unresolved" and states[1] != states[0]:
            raise ValueError("nested workload bounds disagree")
        if proof["denominator_complete"]:
            q = proof["qualification_grid"][key]
            if threshold(q["completed_team_games"], m) != q["minimum_opportunities"]:
                raise ValueError("threshold differs from production")
            for state in states:
                if state != "unresolved" and (state == "clears") != q["participation_qualified"]:
                    raise ValueError("bound contradicts known exposure")


def index_plays(plays, roster, schedule):
    """Count each clean primary once, each uncertain play at most once per envelope."""
    participants = defaultdict(set)
    opportunities = Counter()
    dropbacks = Counter()
    ambiguous = Counter()
    seen = set()
    for play in plays:
        game, team = key = play["game_id"], play["offense_team"]
        identity = game, play["play_id"]
        if (
            identity in seen
            or key not in schedule
            or schedule[key].kickoff != aware_time(play["scheduled_kickoff"])
        ):
            raise ValueError("duplicate play or invalid schedule link")
        seen.add(identity)
        if play["issues"] or not play["context_outcome_complete"]:
            ambiguous[key] += 1
            continue
        actors = play["actors"]
        primary = actors["dropback"] or actors["rusher"]
        if primary is None or play["event_kind"] not in {
            "pass",
            "sack",
            "scramble",
            "non_dropback_run",
        }:
            ambiguous[key] += 1
            continue
        if (
            (play["event_kind"] == "scramble" and actors["rusher"] != actors["dropback"])
            or (play["event_kind"] in {"pass", "sack"} and actors["rusher"] is not None)
            or (play["event_kind"] == "non_dropback_run" and actors["dropback"] is not None)
        ):
            raise ValueError("inconsistent primary actor")
        for feature in actor_features(play):
            kind, player = feature.split("/")
            validate_player_id(player)
            participants[player].add(key)
            row = roster.get((player, game, team))
            if row is None or row["observed_offensive_participation"] is not True:
                raise ValueError("clean actor absent from joined evidence")
            if kind != "target" and not row["issues"] and row["source_position_role"] == "QB":
                opportunities[player] += 1
                if kind == "dropback":
                    dropbacks[player] += 1
    return participants, opportunities, dropbacks, ambiguous


def analyze(ledger, evidence, games, season, week, cutoff):
    """Cut on week before counting appearances, possible teams or workloads."""
    if type(week) is not int or not 1 <= week <= 18:
        raise ValueError("invalid regular-season prefix")
    games = [g for g in games if int(g.game_id.split("_")[1]) <= week]
    schedule = {(g.game_id, g.team_id): g for g in games}
    if (
        not games
        or len(schedule) != len(games)
        or any(int(g.game_id[:4]) != season or g.completed_at > cutoff for g in games)
    ):
        raise ValueError("unavailable or duplicate schedule")
    for (game_id, _), g in schedule.items():
        for team in game_id.split("_")[2:]:
            if (game_id, team) not in schedule or schedule[(game_id, team)].kickoff != g.kickoff:
                raise ValueError("team-game pair incomplete or kickoff inconsistent")
    plays = [p for p in ledger["plays"] if p["week"] <= week]
    if {(p["game_id"], p["offense_team"]) for p in plays} != set(schedule):
        raise ValueError("incomplete offensive game coverage")
    clean, _ = prepare_plays({**ledger, "plays": plays}, season=season)
    cohorts = make_cohorts(clean, evidence, {"issues": [], "assignments": []}, games, cutoff=cutoff)
    roster = cohorts["roster"]
    participants, opps, backs, ambiguous = index_plays(plays, roster, schedule)
    if not backs or any(opps[p] != len(cohorts["opportunities"][("QB", p)]) for p in backs):
        raise ValueError("QB plays disagree with existing positional cohorts")
    observations = defaultdict(list)
    joined = defaultdict(list)
    for (player, game_id, team), row in roster.items():
        if (game_id, team) not in schedule:
            raise ValueError("joined observation outside schedule")
        joined[player].append(row)
    for row in evidence["roster_observations"]:
        if row["game_type"] == "REG" and row["week"] <= week:
            if row["season"] != season:
                raise ValueError("roster season mismatch")
            observations[row["player_id"]].append(row)
    rows = {}
    for player in sorted(backs):
        proof = exposure_diagnostic(
            player,
            "QB",
            cohorts,
            evidence,
            games,
            season=season,
            week=week,
            cutoff=cutoff,
            multipliers=GRID,
        )
        required = participants[player]
        source = observations[player]
        teams = {v["team"] for v in source}
        entries = joined[player]
        listed = {(v["week"], v["team"]) for v in source}
        item = dict(
            previous_proof=proof["denominator_complete"],
            previous_reasons=proof["unresolved_reasons"],
            dropbacks=backs[player],
        )
        rows[player] = item
        if (
            not source
            or len({v["week"] for v in source}) != len(source)
            or any(v["issues"] or v["source_position_role"] != "QB" for v in source + entries)
            or any((int(g.split("_")[1]), team) not in listed for g, team in required)
        ):
            if proof["denominator_complete"]:
                raise ValueError("role issue contradicts narrow proof")
            item["status"] = "role_or_identity_unresolved"
            continue
        uncertain = sum(ambiguous[key] for key in required)
        scenarios = {}
        by_count = {}
        for s in SCENARIOS:
            allowed = None if s == "league" else teams
            optional = slots(schedule, required, ambiguous, allowed)
            scenarios[s] = envelope(len(required), opps[player], uncertain, optional)
            curve = allowance_curve(schedule, required, ambiguous, allowed, optional)
            by_count[s] = {}
            for m in GRID:
                key = str(m)
                known = proof["qualification_grid"][key] if proof["denominator_complete"] else None
                by_count[s][key] = conditional(
                    curve,
                    len(required),
                    opps[player],
                    lambda g, m=m: threshold(g, m),
                    scenarios[s]["grid"][key]["state"],
                    known,
                )
        check_proof(proof, scenarios)
        item.update(
            status="bounded",
            mandatory_games=len(required),
            observed=opps[player],
            uncertain_in_mandatory_games=uncertain,
            scenarios=scenarios,
            by_count=by_count,
        )
    return dict(
        season=season,
        through_week=max(int(g.game_id.split("_")[1]) for g in games),
        games=len({g.game_id for g in games}),
        team_games=len(games),
        ambiguous=sum(ambiguous.values()),
        players=len(rows),
        dropbacks=sum(backs.values()),
        proven=sum(r["previous_proof"] for r in rows.values()),
        rows=rows,
    )
