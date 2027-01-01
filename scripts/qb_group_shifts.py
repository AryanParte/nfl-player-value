"""Exact QB benchmark diagnostics in a fixed additive QB/team design."""

from collections import Counter
from fractions import Fraction
from itertools import combinations

from scripts.qb_weight_support import distances, tv


def weights(listings, groups):
    """One game per team. A listing with no exposure has no observed team link."""
    check = distances(listings, groups)
    first, split, workload, component = Counter(), Counter(), {}, {}
    n = len(listings)
    seen = set()
    for side, listing in listings.items():
        counts = groups[side]
        if not counts.keys().isdisjoint(seen) or listing in seen:
            raise ValueError("identity spans sides")
        seen.update(counts)
        seen.add(listing)
        first[listing] += Fraction(1, n)
        if listing not in counts:
            component[listing] = ("cold", listing)
        for player, volume in counts.items():
            component[player] = ("team", side)
            workload[player] = volume
            split[player] = Fraction(volume, n * counts.total())
    total = sum(workload.values())
    rules = dict(
        first=first,
        equal_positive={p: Fraction(1, len(workload)) for p in workload},
        opportunity={p: Fraction(v, total) for p, v in workload.items()},
        within_side=split,
    )
    for name, expected in check["tv_from_first"].items():
        if tv(first, rules[name]) != expected:
            raise ValueError("disagrees with benchmark weights")
    return rules, component, workload


def project(coef, component):
    result = Counter()
    for p, value in coef.items():
        result[component[p]] += value
    return result


def contrast(old, new, component, groups):
    """A shift on every QB of a team can be offset on every one of its plays."""
    a, b = project(old, component), project(new, component)
    delta = {g: a[g] - b[g] for g in component.values()}
    witness = {g: int(v > 0) for g, v in delta.items()}
    bound = sum(abs(v) for v in delta.values()) / 2
    attained = sum((old.get(p, 0) - new.get(p, 0)) * witness[g] for p, g in component.items())
    if attained != bound or Fraction(tv(a, b)) != bound or bound > Fraction(tv(old, new)):
        raise ValueError("group shift bound mismatch")
    for side, counts in groups.items():
        team_shift = -witness["team", side]
        if any(witness[component[p]] + team_shift for p in counts):
            raise ValueError("fitted play moved")
    cold = [v for (kind, _), v in delta.items() if kind == "cold"]
    cold_only = max(sum(v for v in cold if v > 0), -sum(v for v in cold if v < 0))
    if cold_only > bound:
        raise ValueError("isolated shift exceeds full bound")
    return dict(
        player_tv=tv(old, new),
        group_tv=str(bound),
        cold_only=str(cold_only),
        invariant=not any(delta.values()),
    )


def invariant_counts(base, component, workload):
    """Compare player-space and group-space coefficients of cumulative contrasts."""
    mass = project(base, component)
    players = tuple(workload)
    groups = set(component.values())

    def changes(p):
        n = workload[p]
        raw = {q: n * (int(p == q) - base.get(q, 0)) for q in component}
        shifted = {g: n * (int(g == component[p]) - mass[g]) for g in groups}
        if project(raw, component) != shifted or sum(shifted.values()):
            raise ValueError("own contrast does not reconcile")
        return raw, shifted

    rows = {p: changes(p) for p in players}
    own = sum(not any(v.values()) for _, v in rows.values())
    stable_pairs = equal_pairs = 0
    for i, j in combinations(players, 2):
        left, a = rows[i]
        right, b = rows[j]
        original = {p: left[p] - right[p] for p in component}
        expected = project(original, component)
        if any(expected[g] != a[g] - b[g] for g in groups):
            raise ValueError("pair contrast does not reconcile")
        if workload[i] == workload[j]:
            equal_pairs += 1
            if any(original[p] != workload[i] * (int(i == p) - int(j == p)) for p in component):
                raise ValueError("equal workload did not cancel benchmark")
        stable_pairs += int(not any(expected.values()))
    return dict(
        actors=len(players),
        invariant_totals=own,
        pairs=len(players) * (len(players) - 1) // 2,
        equal_workload_pairs=equal_pairs,
        invariant_pairs=stable_pairs,
    )


def analyze(listings, groups):
    rules, component, workload = weights(listings, groups)
    return dict(
        groups=len(set(component.values())),
        isolated=sum(k == "cold" for k, _ in component.values()),
        benchmark_shifts={
            name: contrast(rules["first"], base, component, groups)
            for name, base in rules.items()
            if name != "first"
        },
        cumulative={
            name: invariant_counts(base, component, workload)
            for name, base in rules.items()
            if name != "within_side"
        },
    )
