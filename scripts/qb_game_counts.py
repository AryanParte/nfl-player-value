"""Determine what exact stint game counts alone could resolve in the QB study."""

from collections import defaultdict
from itertools import accumulate, groupby


def allowance_curve(schedule, required, ambiguous, teams, optional):
    """Independently optimize over raw sides for every attainable game count."""
    sides = defaultdict(list)
    for key, game in schedule.items():
        if teams is None or game.team_id in teams:
            sides[game.kickoff].append(key)
    curve = {0: 0}
    for keys in sides.values():
        fixed = required.intersection(keys)
        if len(fixed) > 1:
            raise ValueError("multiple required sides at one kickoff")
        choices = [(1, ambiguous[k]) for k in fixed or keys]
        if not fixed:
            choices.append((0, 0))
        updated = {}
        for g, allowance in curve.items():
            for count, extra in choices:
                updated[g + count] = max(updated.get(g + count, 0), allowance + extra)
        curve = updated
    known = sum(ambiguous[k] for k in required)
    greedy = dict(
        enumerate(accumulate(sorted(optional, reverse=True), initial=known), start=len(required))
    )
    if curve != greedy:
        raise ValueError("game-count curve disagrees with sorted allowances")
    return curve


def conditional(curve, played, observed, minimum, overall, known=None):
    """Classify each possible denominator, preserving nonmonotone transitions."""

    def state(g):
        threshold = minimum(g)
        if g < 3 or observed + curve[g] < threshold:
            return "short"
        if played >= 3 and observed >= threshold:
            return "clears"
        return "unresolved"

    ranges = []
    for outcome, games in groupby(sorted(curve), key=state):
        counts = list(games)
        ranges.append(dict(first=counts[0], last=counts[-1], state=outcome))
    states = {segment["state"] for segment in ranges}
    aggregate = ranges[0]["state"] if len(states) == 1 else "unresolved"
    if aggregate != overall:
        raise ValueError("conditional decisions disagree with envelope")
    if known is not None:
        g = known["completed_team_games"]
        expected = "clears" if known["participation_qualified"] else "short"
        if g not in curve or state(g) not in {expected, "unresolved"}:
            raise ValueError("conditional decision contradicts exposure proof")
    if overall != "unresolved":
        needed = "already_bounded"
    elif "unresolved" in states:
        needed = "may_need_game_evidence"
    else:
        needed = "game_count_decides"
    return dict(needed=needed, ranges=ranges)
