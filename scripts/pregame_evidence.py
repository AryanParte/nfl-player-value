"""Scheduled chart evidence and bounds on the influence of missing first units."""

from collections import Counter, defaultdict
from math import fsum, isclose

from scripts.chart_timing import Cell, ROLES, cell_weights, chart, reconcile


def _choice(game, pairs):
    if game.kickoff is None:
        return None, "unknown_kickoff"
    prior = [p for p in pairs if p.available < game.kickoff]
    if not prior:
        return None, "no_pregame_pair"
    latest = prior[-1]
    source = latest.schedule.get(game.game_id)
    if not source or game.team_id not in source["teams"] or source["kickoff"] != game.kickoff:
        return latest, "schedule_disagreement"
    # A revised later kickoff must not turn post-start news into pregame evidence.
    for p in prior:
        g = p.schedule.get(game.game_id)
        if g and g["kickoff"] is not None and latest.available >= g["kickoff"]:
            return latest, "earlier_kickoff_crossed"
    return latest, None


def lock(games, pairs):
    """Select a single prior vintage for each game before inspecting any chart."""
    if (
        not pairs
        or len({p.available for p in pairs}) != len(pairs)
        or len({p.label for p in pairs}) != len(pairs)
        or any(p.observed > p.available for p in pairs)
    ):
        raise ValueError("invalid paired evidence times or labels")
    ordered = sorted(pairs, key=lambda p: p.available)
    selected, cells, groups = {}, {}, defaultdict(list)
    for g in games:
        p, error = _choice(g, ordered)
        key = g.team_id, g.game_id
        if key in selected:
            raise ValueError("duplicate side")
        selected[key] = p.label if p else None
        if error:
            for role in ROLES:
                cells[g.team_id, g.game_id, role] = Cell(None, (), (error,))
        else:
            groups[p.label].append(g)
    for p in ordered:
        if games_for_source := groups[p.label]:
            cells.update(chart(games_for_source, p.rows(), observed=p.observed))
    return reconcile(cells, cells), selected


def evidence_rows(games, cells, selected):
    result = []
    for g in games:
        key = g.team_id, g.game_id
        for role in ROLES:
            cell = cells[g.team_id, g.game_id, role]
            if not cell.issues and (not cell.members or not cell.time or not selected[key]):
                raise ValueError("incomplete pregame evidence")
            result.append(
                dict(
                    game_id=g.game_id,
                    team=g.team_id,
                    role=role,
                    scheduled_kickoff=g.kickoff.isoformat() if g.kickoff else None,
                    source=selected[key],
                    snapshot=cell.time.isoformat() if cell.time else None,
                    issues=cell.issues,
                    members=() if cell.issues else cell.members,
                )
            )
    return result


def _equal(a, b):
    if not isclose(a, b, rel_tol=0, abs_tol=1e-12):
        raise ValueError("inconsistent benchmark mass or TV")


def distance(first, second):
    """Two checks on uniform membership TV, including unequal role multiplicity."""
    a, b = set(first), set(second)
    if not a or not b or len(a) != len(first) or len(b) != len(second):
        raise ValueError("nonempty distinct membership required")
    result = fsum(abs((x in a) / len(a) - (x in b) / len(b)) for x in a | b) / 2
    _equal(result, 1 - len(a & b) / max(len(a), len(b)))
    return result


def benchmark(games, role, locked, reference=None):
    """Keep unresolved weight in the denominator. Do not form partial player weights."""
    weights = cell_weights(games)
    by_team = defaultdict(set)
    for g in games:
        by_team[g.team_id].add(g.game_id)
    valid, missing, observed = [], [], []
    reasons = Counter()
    changed = 0
    for (team, gid), mass in weights.items():
        _equal(mass * len(by_team) * len(by_team[team]), 1)
        key = team, gid, role
        cell = locked[key]
        other = reference[key] if reference is not None else None
        if cell.issues or (other and other.issues):
            missing.append(mass)
            reasons.update(cell.issues)
            if other:
                reasons.update("retrospective_" + issue for issue in other.issues)
            continue
        if not cell.members:
            raise ValueError("empty lock without reason")
        valid.append(mass)
        if other:
            tv = distance(cell.members, other.members)
            observed.append(tv * mass)
            changed += int(tv > 0)
    _equal(fsum(valid) + fsum(missing), 1)
    report = dict(
        valid=len(valid),
        unresolved=len(missing),
        complete=not missing,
        issues=dict(reasons),
        unresolved_mass=fsum(missing),
    )
    if reference is not None:
        report.update(
            agree=len(valid) - changed,
            disagree=changed,
            weighted_cell_tv=[fsum(observed), min(1.0, fsum(observed + missing))],
        )
    return report
