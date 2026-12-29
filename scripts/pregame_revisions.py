"""Compare the same scheduled sides across verified vintages before aggregating."""

from collections import Counter, defaultdict

from nfl_value.offensive_inputs import EXCLUSION_FLAGS, _actors
from nfl_value.source_audit import integer
from scripts import chart_timing as charts
from scripts import dropback_support as support


def index(rows, sides):
    """Keep play keys. Reconcile with the existing actor-conflict and exclusion policy."""
    rows = list(rows)
    counts, unknown, conflicts = support.events(rows, sides)
    linked = {}
    teams = defaultdict(set)
    for row in rows:
        if (
            row["qb_dropback"] != "1"
            or row["play_type"] not in {"pass", "run"}
            or any(row[f] == "1" for f in EXCLUSION_FLAGS)
        ):
            continue
        key = row["game_id"], integer(row["play_id"], "play_id")
        team = row["posteam"]
        kind, actors, issues = _actors(row)
        p = (
            actors["dropback"]
            if kind in {"pass", "sack", "scramble"}
            and not issues
            and all(row[f] == "0" for f in EXCLUSION_FLAGS)
            else None
        )
        linked[key] = (team, p)
        if p:
            teams[key[0], p].add(team)
    for key, (team, p) in linked.items():
        if p and len(teams[key[0], p]) != 1:
            linked[key] = (team, None)
    observed = Counter((team, gid, p) for (gid, _), (team, p) in linked.items())
    expected = {(team, gid, p): n for (team, gid), c in counts.items() for p, n in c.items()}
    if observed != expected:
        raise ValueError("play links disagree with side counts")
    return linked, (counts, unknown, conflicts)


def revisions(old, new):
    """Do not net away deletions, actor substitutions or relabeled teams."""
    shared = old.keys() & new.keys()
    return dict(
        added=len(new.keys() - old.keys()),
        removed=len(old.keys() - new.keys()),
        common=len(shared),
        unchanged=sum(old[k] == new[k] for k in shared),
        changed_team=sum(old[k][0] != new[k][0] for k in shared),
        changed_actor=sum(old[k][1] != new[k][1] for k in shared),
    )


def chart_changes(sides, old, new):
    results = {}
    for role in charts.ROLES:
        counts = Counter()
        for side in sides:
            key = side.team_id, side.game_id, role
            a, b = old[key], new[key]
            if a.issues or b.issues:
                tag = (
                    "both_unresolved"
                    if a.issues and b.issues
                    else "lost"
                    if b.issues
                    else "resolved"
                )
            else:
                tag = "same" if a.members == b.members else "changed"
            counts[tag] += 1
            if a.members != b.members:
                counts["members_changed"] += 1
            if a.issues != b.issues:
                counts["issues_changed"] += 1
        results[role] = dict(counts)
    return results


def paired(old, new):
    before, after = old["games"], new["games"]
    if old["inventory"] != new["inventory"]:
        raise ValueError("cohort mismatch")
    common = before & after

    def eligible(view):
        return {k: v for k, v in view["links"].items() if k[0] in common}

    sides = [s for s in old["sides"] if s.game_id in common]
    return dict(
        shared_games=sorted(common),
        new_games=sorted(after - before),
        pending=sorted(old["inventory"] - (before | after)),
        lost_games=sorted(before - after),
        shared_dropbacks=revisions(eligible(old), eligible(new)),
        shared_charts=chart_changes(sides, old["later"], new["later"]),
    )
