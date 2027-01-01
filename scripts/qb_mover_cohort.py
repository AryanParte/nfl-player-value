"""Count distinct changes of offense and overlapping mover groups before fitting."""

from collections import Counter, defaultdict
from fractions import Fraction
from math import comb

from nfl_value.source_audit import aware_time


def planning(n):
    """Optimistic independent sign-test design. No observed loss enters here."""
    if type(n) is not int or n < 0:
        raise ValueError("bad block count")
    tail = 0
    k = n + 1
    for j in range(n, -1, -1):
        tail += comb(n, j)
        if 20 * tail > 2**n:
            break
        k = j
    alternative = sum(comb(n, j) * 3**j for j in range(k, n + 1))
    return dict(
        units=n,
        critical_wins=k if k <= n else None,
        power=float(Fraction(alternative, 4**n)),
        sufficient=5 * alternative >= 4 * 4**n,
    )


def target():
    for n in range(1, 101):
        result = planning(n)
        if result["sufficient"]:
            return result
    raise ValueError("power target not reached")


def blocks(history, rows):
    """Group by common games or any prior or destination offense, transitively."""
    connections = defaultdict(set)
    for row in rows:
        player = row["qb"]
        for t in history[player] | {row["offense_team"]}:
            connections["team", t].add(player)
        connections["game", row["game_id"]].add(player)
    labels = {p: p for group in connections.values() for p in group}
    for group in connections.values():
        components = {labels[p] for p in group}
        for p, label in labels.items():
            if label in components:
                labels[p] = min(components)
    return labels


def split(train, test, year):
    """Use prior-season links only. No grouping on observed outcome or user eligibility."""
    if not train or not test:
        raise ValueError("empty window")
    history = defaultdict(set)
    seen = set()
    for season, rows in [(year - 1, train), (year, test)]:
        for r in rows:
            key = r["game_id"], r["play_id"]
            if key in seen:
                raise ValueError("duplicate play key")
            seen.add(key)
            if not key[0].startswith(f"{season}_{r['week']:02d}_") or not (
                (1 if season < year else 11) <= r["week"] <= (18 if season < year else 16)
            ):
                raise ValueError("wrong season or week")
            if season < year:
                history[r["qb"]].add(r["offense_team"])
    if max(aware_time(r["scheduled_kickoff"]) for r in train) >= min(
        aware_time(r["scheduled_kickoff"]) for r in test
    ):
        raise ValueError("training overlaps test")
    strata = {"mover": [], "returning": [], "unseen": []}
    for i, r in enumerate(test):
        prior = history.get(r["qb"])
        group = "unseen" if not prior else "returning" if r["offense_team"] in prior else "mover"
        strata[group].append(i)
    counts = {}
    for name, indices in strata.items():
        rows = [test[i] for i in indices]
        counts[name] = dict(
            plays=len(rows),
            players=len({r["qb"] for r in rows}),
            games=len({r["game_id"] for r in rows}),
        )
    moves = [test[i] for i in strata["mover"]]
    labels = blocks(history, moves)
    units = Counter(labels.values())
    workloads = Counter(r["qb"] for r in moves)
    destinations = {r["offense_team"] for r in moves}
    if set(labels) != workloads.keys() or sum(len(i) for i in strata.values()) != len(test):
        raise ValueError("mover accounting mismatch")
    report = dict(
        strata=counts,
        training_players=len(history),
        test_plays=len(test),
        prior_teams=len(set().union(*(history[p] for p in workloads))),
        destination_teams=len(destinations),
        player_destinations=len({(r["qb"], r["offense_team"]) for r in moves}),
        block_sizes=sorted(units.values()),
        dropbacks_per_mover=sorted(workloads.values()),
        independent_planning=planning(len(units)),
        descriptive_feasible=len(workloads) >= 2 and len(destinations) >= 2,
    )
    return report, strata, labels
