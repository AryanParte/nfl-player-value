"""Structural tests of listed line changes. No outcomes or assignment inference."""

from collections import Counter, defaultdict
from dataclasses import dataclass

from nfl_value.first_unit import select_first_units
from nfl_value.source_audit import aware_time
from nfl_value.weekly_rosters import MISSING

SLOTS = {3: "OT", 4: "OG", 5: "C", 6: "OG", 7: "OT"}
LABELS = {"OL", "G", "T", "C", "OG", "OT", "LT", "LG", "RG", "RT"}


@dataclass(frozen=True)
class Chart:
    players: tuple[tuple[str, str], ...] = ()
    issues: tuple[str, ...] = ()

    def __post_init__(self):
        if self.issues:
            if self.players:
                raise ValueError("partial line")
            return
        if len(self.players) != 5 or any(
            len({pair[j] for pair in self.players}) != 5 for j in (0, 1)
        ):
            raise ValueError("expected five distinct players")

    @property
    def ids(self):
        return tuple(p for p, _ in self.players)


def select(rows, sides, observed):
    report = select_first_units(rows, sides)
    problems = defaultdict(set)
    by_side = defaultdict(dict)
    for row in report["selections"]:
        if aware_time(row["snapshot_at"]) > observed:
            problems[row["team_id"], row["game_id"]].add("snapshot_after_retrieval")
    for row in report["issues"]:
        if row["role"] in SLOTS.values():
            problems[row["team_id"], row["game_id"]].add(row["reason"])
    for row in report["assignments"]:
        if row["role"] in SLOTS.values():
            key = row["team_id"], row["game_id"]
            (slot,) = row["slots"]
            if slot in by_side[key] or SLOTS.get(slot) != row["role"]:
                raise ValueError("unexpected line slot")
            by_side[key][slot] = row["player_id"], row["espn_id"]
    result = {}
    for side in sides:
        key = side.team_id, side.game_id
        if problems[key]:
            result[key] = Chart(issues=tuple(sorted(problems[key])))
        else:
            if by_side[key].keys() != SLOTS.keys():
                raise ValueError("selector dropped a line slot")
            result[key] = Chart(tuple(by_side[key][slot] for slot in SLOTS))
    return result


def archives(sides, times):
    """Latest complete receipt before kickoff. No search for better chart quality."""
    grouped = defaultdict(list)
    for side in sides:
        candidates = ((t, ref) for ref, t in times.items() if t < side.kickoff)
        chosen = max(candidates, default=(None, None))[1]
        grouped[chosen].append(side)
    return grouped


def corroborate(lines, weeks, observations):
    weekly = defaultdict(list)
    espn = defaultdict(set)
    for row in observations:
        if row["game_type"] != "REG":
            continue
        week = row["week"]
        player = row["player_id"]
        weekly[week, player].append(row)
        if row["espn_id"] not in MISSING:
            espn[week, row["espn_id"]].add(player)
    checked, labels, flags = {}, Counter(), Counter()
    for key, chart in lines.items():
        team, game = key
        week = weeks[game]
        problems = set(chart.issues)
        for player, alias in chart.players:
            rows = weekly[week, player]
            if len(rows) != 1:
                problems.add("ambiguous_week" if rows else "missing_week")
                continue
            row = rows[0]
            labels[row["primary_position"]] += 1
            if row["team"] != team:
                problems.add("team_conflict")
            if row["primary_position"] not in LABELS:
                problems.add("incompatible_position")
            if set(row["issues"]) - {"primary_position_unreviewed"}:
                problems.add("weekly_issue")
            if (row["espn_id"] not in MISSING and row["espn_id"] != alias) or (
                espn[week, alias] - {player}
            ):
                problems.add("espn_conflict")
        checked[key] = Chart(issues=tuple(sorted(problems))) if problems else chart
        flags.update(problems)
    return checked, dict(literal_labels=labels, affected_sides=flags)


def change(previous, current):
    if not previous or not current:
        return "unknown"
    if previous == current:
        return "unchanged"
    return "permuted" if set(previous) == set(current) else "different"


def variation(lines, weeks, cells):
    """One observation per QB/team/game. Count snaps only once across those cells."""
    groups = defaultdict(dict)
    covered = set()
    for qb, team, _, game, workload in cells:
        group = groups[qb, team]
        week = weeks[game]
        if week in group or type(workload) is not int or workload < 1:
            raise ValueError("duplicate week or invalid count")
        group[week] = lines[team, game].ids, workload
        covered.add((team, game))
    if not groups or covered != lines.keys():
        raise ValueError("team-game coverage mismatch")
    states, changed_slots, support = Counter(), Counter(), Counter()
    players = defaultdict(set)
    for (qb, _), group in groups.items():
        sets = Counter(frozenset(line) for line, _ in group.values() if line)
        # Removing one game can eliminate at most one singleton set.
        robust = len(sets) >= 3 or (len(sets) == 2 and min(sets.values()) >= 2)
        previous = None
        for week in sorted(group):
            line, count = group[week]
            state = "first" if previous is None else change(previous, line)
            states[state] += 1
            if state in {"different", "permuted"}:
                changed_slots[str(sum(a != b for a, b in zip(previous, line, strict=True)))] += 1
            previous = line
            for name, eligible in (
                ("all", True),
                ("listed", bool(line)),
                ("multiple_sets", line and len(sets) > 1),
                ("deletion_stable", line and robust),
            ):
                if eligible:
                    support[name + "_cells"] += 1
                    support[name + "_plays"] += count
                    players[name].add(qb)
    return dict(
        team_games=len(lines),
        complete=sum(bool(c.players) for c in lines.values()),
        transitions=states,
        changed_slots=changed_slots,
        support=support,
        quarterbacks={name: len(group) for name, group in players.items()},
    )


def agreement(lines, snaps):
    """Count listed identities found on each observed snap, never impute a missing chart."""
    presence = Counter()
    sides = defaultdict(set)
    for key, offense in snaps:
        players = lines[key].ids
        if len(offense) != 11 or len(set(offense)) != 11:
            raise ValueError("invalid offensive participation")
        found = str(len(set(players).intersection(offense))) if players else "unknown"
        presence[found] += 1
        sides[key].add(found)
    games = Counter()
    for values in sides.values():
        if "unknown" in values:
            games["unknown"] += 1
        elif values == {"5"}:
            games["always"] += 1
        elif "5" in values:
            games["sometimes"] += 1
        else:
            games["never"] += 1
    return dict(snaps=presence, team_games=games)
