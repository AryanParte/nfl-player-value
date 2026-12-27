"""Audit timing and membership of complete team-game charts without filling gaps."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from math import fsum, isclose

from nfl_value.first_unit import DEFAULT_MAX_AGE, DEFENSE_ROLES, select_first_units
from nfl_value.source_audit import aware_time

ROLES = ("QB", *DEFENSE_ROLES)


@dataclass(frozen=True)
class Cell:
    time: datetime | None
    members: tuple[tuple[str, str], ...]
    issues: tuple[str, ...] = ()


def chart(games, rows, hours=0, *, observed=None):
    """Apply the real selector at an earlier boundary, keeping age at actual kickoff."""
    lag = timedelta(hours=hours)
    if lag < timedelta(0) or lag >= DEFAULT_MAX_AGE:
        raise ValueError("invalid chart lag")
    window = [replace(g, kickoff=g.kickoff - lag) for g in games]
    selected = select_first_units(
        rows, window, requested_roles=ROLES, max_age=DEFAULT_MAX_AGE - lag
    )
    snapshots = {
        (s["team_id"], s["game_id"]): aware_time(s["snapshot_at"]) for s in selected["selections"]
    }
    problems, members = defaultdict(set), defaultdict(list)
    for row in selected["issues"]:
        problems[row["team_id"], row["game_id"], row["role"]].add(row["reason"])
    for row in selected["assignments"]:
        members[row["team_id"], row["game_id"], row["role"]].append(
            (row["player_id"], row["espn_id"])
        )
    cells = {}
    for game in games:
        stamp = snapshots.get((game.team_id, game.game_id))
        for role in ROLES:
            key = game.team_id, game.game_id, role
            group, errors = tuple(sorted(members[key])), problems[key]
            if stamp and observed and stamp > observed:
                errors.add("snapshot_after_retrieval")
            if not errors and (
                not stamp
                or not group
                or len(group) != len(set(group))
                or (role == "QB" and len(group) != 1)
                or not lag < game.kickoff - stamp <= DEFAULT_MAX_AGE
            ):
                raise ValueError("inconsistent selection")
            cells[key] = Cell(stamp, group, tuple(sorted(errors)))
    return cells


def as_recorded(games, receipts, read):
    """Latest complete receipt before kickoff. Invalid newer evidence never rolls back."""
    by_time = {available: (source, observed) for source, available, observed in receipts}
    if len(by_time) != len(receipts) or any(t < observed for t, (_, observed) in by_time.items()):
        raise ValueError("ambiguous or inverted receipt time")
    batches, cells = defaultdict(list), {}
    for game in games:
        before = [t for t in by_time if t < game.kickoff]
        if before:
            batches[max(before)].append(game)
        else:
            for role in ROLES:
                cells[game.team_id, game.game_id, role] = Cell(None, (), ("no_prior_receipt",))
    for when, group in sorted(batches.items()):
        source, observed = by_time[when]
        cells.update(chart(group, read(source), observed=observed))
    return cells


def reconcile(reference, alternative):
    """Detect aliases spanning different receipt groups, also comparing with reference."""
    if reference.keys() != alternative.keys():
        raise ValueError("different chart universes")
    peers, inverse = defaultdict(set), defaultdict(set)
    for side in (reference, alternative):
        for cell in side.values():
            for gsis, espn in cell.members:
                peers[gsis].add(espn)
                inverse[espn].add(gsis)
    result = {}
    for key, cell in alternative.items():
        errors = set(cell.issues)
        if any(len(peers[p]) != 1 or len(inverse[e]) != 1 for p, e in cell.members):
            errors.add("cross_receipt_identity_conflict")
        result[key] = replace(cell, issues=tuple(sorted(errors)))
    return result


def cell_weights(games):
    counts = Counter(g.team_id for g in games)
    result = {(g.team_id, g.game_id): 1 / (len(counts) * counts[g.team_id]) for g in games}
    if len(result) != len(games) or not isclose(fsum(result.values()), 1, abs_tol=1e-12, rel_tol=0):
        raise ValueError("missing or duplicate team-game")
    return result


def compare(weights, reference, alternative, role):
    groups = defaultdict(list)
    issues = Counter()
    for (team, game), weight in weights.items():
        old, new = (side[team, game, role] for side in (reference, alternative))
        if new.issues:
            issues.update(new.issues)
            if "no_prior_receipt" in new.issues:
                label = "no_prior_receipt"
            elif "stale_snapshot" in new.issues:
                label = "stale"
            else:
                label = "invalid"
        elif old.issues:
            label = "reference_invalid"
        elif old.members != new.members:
            label = "changed"
        elif old.time == new.time:
            label = "same_members_and_time"
        else:
            label = "same_members_different_time"
        groups[label].append(weight)
    return {
        "dispositions": {k: {"cells": len(v), "mass": fsum(v)} for k, v in groups.items()},
        "issues": dict(issues),
    }


def qb_chart(view):
    """Adapter for the existing position, identity and benchmark policy."""
    errors, assignments = [], []
    for (team, game, role), cell in view.items():
        if role != "QB":
            continue
        key = dict(team_id=team, game_id=game, role=role)
        if cell.issues:
            errors.extend(dict(key, reason=reason) for reason in cell.issues)
        else:
            ((player, _),) = cell.members
            assignments.append(dict(key, player_id=player, snapshot_at=cell.time.isoformat()))
    return dict(assignments=assignments, issues=errors)
