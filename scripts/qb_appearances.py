"""Positive QB appearance evidence only. Never infer a stint, workload, or points."""

from collections import Counter, defaultdict
from typing import NamedTuple

from nfl_value.baseline import actor_features
from nfl_value.offensive_inputs import EXCLUSION_FLAGS
from nfl_value.participation import GSIS, inspect_lineup, participation_key


class Appearance(NamedTuple):
    game: str
    play: int
    team: str
    player: str
    channel: str

    @property
    def side(self):
        return self.game, self.team

    @property
    def key(self):
        return self.game, self.play


def qb_sides(roster, cohort):
    result = defaultdict(set)
    for (player, game, team), row in roster.items():
        if player in cohort and not row["issues"] and row["source_position_role"] == "QB":
            result[game, team].add(player)
    return result


def clean_events(plays, sides):
    events = []
    for p in plays:
        if p["issues"] or not p["context_outcome_complete"]:
            continue
        side = p["game_id"], p["offense_team"]
        players = {f.split("/")[1] for f in actor_features(p)}
        for player in sorted(players & sides.get(side, set())):
            events.append(Appearance(side[0], p["play_id"], side[1], player, "modeled"))
    return events


def _extra_actor(row):
    flags = [row[f] for f in EXCLUSION_FLAGS]
    if flags.count("1") != 1 or flags.count("0") != 2 or row["aborted_play"] != "0":
        return None, "uncertain_flags"
    kneel, spike, _ = flags
    play = row["play_type"]
    if kneel == "1" and play in ("run", "qb_kneel"):
        channel, run = "kneel", True
    elif spike == "1" and play in ("pass", "qb_spike"):
        channel, run = "spike", False
    elif flags[2] == "1" and play in ("run", "pass"):
        channel, run = "conversion", play == "run"
    else:
        return None, "ineligible_type"
    primary, other = row["rusher_player_id"], row["passer_player_id"]
    if not run:
        primary, other = other, primary
    if not GSIS.fullmatch(primary) or other not in {"", "NA"}:
        return None, "unclear_primary"
    return primary, channel


def excluded_events(source, games, modeled, sides):
    """Only use explicitly flagged plays that are outside the frozen ledger."""
    seen = set()
    events = []
    rejected = Counter()
    for row in source:
        game = row["game_id"]
        if row["season_type"] != "REG" or game not in games:
            continue
        key = game, int(row["play_id"])
        if key in seen:
            raise ValueError("duplicate PBP key")
        seen.add(key)
        if not any(row[f] == "1" for f in EXCLUSION_FLAGS):
            continue
        if key in modeled:
            raise ValueError("excluded event overlaps modeled ledger")
        player, channel = _extra_actor(row)
        if player is None:
            rejected[channel] += 1
            continue
        team = row["posteam"]
        if {team, row["defteam"]} != set(game.split("_")[2:]):
            raise ValueError("excluded event team mismatch")
        if player not in sides.get((game, team), set()):
            rejected["outside_clean_cohort_join"] += 1
            continue
        events.append(Appearance(game, key[1], team, player, channel))
    if not modeled <= seen:
        raise ValueError("modeled play missing in raw PBP")
    return events, dict(rejected)


def game_sets(events):
    games = defaultdict(set)
    for event in events:
        games[event.player].add(event.side)
    return games


def check_extras(events, rows, paired_games):
    """Compare exact play IDs, even if a player appears elsewhere in that game."""
    expected = {}
    for event in events:
        if event.game in paired_games:
            if event.key in expected:
                raise ValueError("duplicate supplemental play")
            expected[event.key] = event
    results = defaultdict(Counter)
    seen = set()
    for row in rows:
        key = participation_key(row, 2025)
        if key in seen:
            raise ValueError("duplicate participation key")
        seen.add(key)
        if key not in expected:
            continue
        event = expected[key]
        players, issues = inspect_lineup(row)
        if issues:
            outcome = "invalid"
        elif event.team != row["possession_team"] or event.player in players["defense_players"]:
            outcome = "wrong_side"
        elif event.player not in players["offense_players"]:
            outcome = "identity_disagreement"
        else:
            outcome = "corroborated"
        results[event.channel][outcome] += 1
    for key in expected.keys() - seen:
        results[expected[key].channel]["missing"] += 1
    if sum(c.total() for c in results.values()) != len(expected):
        raise ValueError("incomplete event check")
    return dict(results)


def _comparison(a, b):
    return dict(shared=len(a & b), direct_only=len(a - b), lineup_only=len(b - a))


def paired(plays, sides, direct, extra, rich, raw_participation):
    """Compare the same pass/run plays. Whole-game filtering applies to both views."""
    games = {p["game_id"] for p in rich}
    lineup = {(p["game_id"], p["play_id"]): p for p in rich}
    if not games or len(lineup) != len(rich):
        raise ValueError("empty or duplicate lineup")
    matched = [p for p in plays if p["game_id"] in games]
    if (
        len(matched) != len(rich)
        or {(p["game_id"], p["play_id"]) for p in matched} != lineup.keys()
    ):
        raise ValueError("paired plays disagree")
    lineup_games = set()
    for p in matched:
        row = lineup[p["game_id"], p["play_id"]]
        side = p["game_id"], p["offense_team"]
        if (row["offense_team"], row["defense_team"]) != (p["offense_team"], p["defense_team"]):
            raise ValueError("paired teams disagree")
        for player in sides.get(side, set()).intersection(row["offense_players"]):
            lineup_games.add((player, *side))
    outcomes = Counter()
    direct_games = set()
    for a in direct:
        if a.game not in games:
            continue
        row = lineup[a.key]
        if a.player in row["offense_players"]:
            outcomes["corroborated"] += 1
        elif a.player in row["defense_players"]:
            outcomes["wrong_side"] += 1
        else:
            outcomes["identity_disagreement"] += 1
        direct_games.add((a.player, *a.side))

    def three(group):
        return {p for p, n in Counter(p for p, _, _ in group).items() if n >= 3}

    return dict(
        games=len(games),
        modeled_plays=len(matched),
        exact_actor_checks=dict(outcomes),
        player_games=_comparison(direct_games, lineup_games),
        three_games=_comparison(three(direct_games), three(lineup_games)),
        excluded_checks=check_extras(extra, raw_participation, games),
        excluded_outside_paired_games=sum(a.game not in games for a in extra),
    )
