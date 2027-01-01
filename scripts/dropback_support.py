"""Chart support from observed dropback actors. No production, score or eligibility inputs."""

from collections import Counter, defaultdict
from math import fsum

from nfl_value.offensive_inputs import EVENT_FLAGS, EXCLUSION_FLAGS, IDS, _actors
from nfl_value.source_audit import integer
from scripts.chart_timing import cell_weights

FIELDS = {
    "game_id",
    "play_id",
    "season_type",
    "play_type",
    "posteam",
    "defteam",
    *EXCLUSION_FLAGS,
    *EVENT_FLAGS,
    *IDS,
}


def events(rows, sides):
    """Retain flagged dropbacks once. An ambiguous link is never a negative match."""
    valid = {(s.team_id, s.game_id) for s in sides}
    if len(valid) != len(sides):
        raise ValueError("duplicate team-game")
    seen, unknown, raw = set(), Counter(), []
    by_player = defaultdict(set)
    for row in rows:
        game = row["game_id"]
        key = (game, integer(row["play_id"], "play_id"))
        if key in seen:
            raise ValueError("duplicate play")
        seen.add(key)
        if row["season_type"] != "REG":
            raise ValueError("expected regular season")
        if row["play_type"] not in {"pass", "run"} or any(row[f] == "1" for f in EXCLUSION_FLAGS):
            continue
        team, defense = row["posteam"], row["defteam"]
        side = team, game
        if team == defense or side not in valid or (defense, game) not in valid:
            raise ValueError("wrong teams")
        flag = row["qb_dropback"]
        if flag not in {"0", "1"}:
            unknown[side] += 1
        if flag != "1":
            continue
        kind, actors, issues = _actors(row)
        if any(row[f] != "0" for f in EXCLUSION_FLAGS):
            issues.append("unknown_exclusion_flag")
        player = actors["dropback"] if not issues and kind in {"pass", "sack", "scramble"} else None
        raw.append((side, player))
        if player:
            by_player[game, player].add(team)
    result = defaultdict(Counter)
    conflicts = 0
    for side, player in raw:
        if player and len(by_player[side[1], player]) > 1:
            conflicts += 1
            player = None
        result[side][player] += 1
    if sum(c.total() for c in result.values()) != len(raw):
        raise ValueError("lost opportunity")
    return result, unknown, conflicts


def listing(view, side):
    cell = view.get((*side, "QB"))
    if cell is None or cell.issues:
        return None
    ((player, _),) = cell.members
    return player


def support(sides, view, counts, unknown):
    """All scheduled sides retain weight even if their entire share is unidentified."""
    lower, upper = [], []
    sides_by_evidence, events_by_link = Counter(), Counter()
    for side, weight in cell_weights(sides).items():
        player = listing(view, side)
        opportunities = counts.get(side, Counter())
        n = opportunities.total()
        k = opportunities[player] if player else 0
        m = opportunities[None]
        if not player:
            label = "unavailable"
        elif k:
            label = "direct"
        elif n > m:
            label = "only_other_actors"
        else:
            label = "no_linked_event"
        sides_by_evidence[label] += 1
        if player:
            events_by_link.update(listed=k, other=n - k - m, unresolved=m)
        else:
            events_by_link["listing_unavailable"] += n
        if not player or not n or unknown[side]:
            upper.append(weight)
        else:
            lower.append(weight * k / n)
            upper.append(weight * (k + m) / n)
    if events_by_link.total() != sum(c.total() for c in counts.values()):
        raise ValueError("events outside cohort")
    return dict(
        sides=dict(sides_by_evidence),
        events=dict(events_by_link),
        share_bounds=[fsum(lower), fsum(upper)],
    )


def compare(sides, original, later, recorded):
    counts, unknown, conflicts = recorded
    paired = Counter()
    before = after = paired_sides = 0
    for side in cell_weights(sides):
        a, b = listing(original, side), listing(later, side)
        if a is None or b is None:
            continue
        paired_sides += 1
        group = counts.get(side, Counter())
        before += group[a]
        after += group[b]
        for player, n in group.items():
            if player is None:
                tag = "unresolved"
            elif a == player == b:
                tag = "both"
            elif player == a:
                tag = "lost"
            elif player == b:
                tag = "gained"
            else:
                tag = "neither"
            paired[tag] += n
    if (
        before != paired["both"] + paired["lost"]
        or after != paired["both"] + paired["gained"]
        or after - before != paired["gained"] - paired["lost"]
    ):
        raise ValueError("paired link counts disagree")
    return dict(
        flagged=sum(c.total() for c in counts.values()),
        unknown_flags=unknown.total(),
        conflicting_events=conflicts,
        original=support(sides, original, counts, unknown),
        later=support(sides, later, counts, unknown),
        paired_sides=paired_sides,
        paired_events=dict(paired),
    )
