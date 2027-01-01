"""Exact structural checks for an additive season QB and team design."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from math import comb


def partition(teams, links):
    """Merge teams only when the same player appears on both."""
    label = {t: t for t in teams}
    if not label or len(label) != len(teams):
        raise ValueError("invalid team universe")
    for sides in links.values():
        if not sides or not sides <= label.keys():
            raise ValueError("empty or unknown team link")
        connected = {label[t] for t in sides}
        if len(connected) > 1:
            name = min(connected)
            label = {t: name if c in connected else c for t, c in label.items()}
    return label


def verify(teams, links, labels):
    """Check reachability and rank without using the partition algorithm."""
    adjacent = {t: {t} for t in teams}
    pivots = {}
    for sides in links.values():
        # One row per distinct actor/team suffices for rank. Scale the
        # player-demeaned row by its number of distinct teams.
        if len(sides) == 1:
            continue
        for team in sides:
            adjacent[team].update(sides)
            row = {t: Fraction(len(sides) * int(t == team) - int(t in sides)) for t in teams}
            for t in sorted(teams):
                if not row[t]:
                    continue
                if t not in pivots:
                    pivots[t] = {k: v / row[t] for k, v in row.items()}
                    break
                factor = row[t]
                for k in teams:
                    row[k] -= factor * pivots[t][k]
    for t in teams:
        reach = {t}
        stack = [t]
        while stack:
            new = adjacent[stack.pop()] - reach
            reach.update(new)
            stack.extend(new)
        if reach != {s for s in teams if labels[s] == labels[t]}:
            raise ValueError("reachability mismatch")
    if len(pivots) != len(teams) - len(set(labels.values())):
        raise ValueError("incidence rank mismatch")


def describe(teams, links):
    labels = partition(teams, links)
    verify(teams, links, labels)
    sizes = Counter(labels.values())
    return dict(
        actors=len(links),
        multi_team=sum(len(v) > 1 for v in links.values()),
        components=len(sizes),
        size_histogram={str(k): v for k, v in Counter(sizes.values()).items()},
        team_rank=len(teams) - len(sizes),
        supported_team_pairs=sum(comb(n, 2) for n in sizes.values()),
        team_pairs=comb(len(teams), 2),
        links_needed=len(sizes) - 1,
    )


def links_from_counts(counts):
    grouped = defaultdict(set)
    for (player, team, game), volume in counts.items():
        if not player or not game or type(volume) is not int or volume <= 0:
            raise ValueError("expected a positive identified count")
        grouped[player].add(team)
    return dict(grouped)


def stress(teams, games, counts):
    """Keep the team universe fixed even when the last appearance is removed."""
    links = links_from_counts(counts)
    if not {g for _, _, g in counts} <= games:
        raise ValueError("game outside cohort")
    baseline = len(set(partition(teams, links).values()))

    def summary(reduced):
        losses = [len(set(partition(teams, r).values())) - baseline for r in reduced]
        if any(x < 0 for x in losses):
            raise ValueError("deletion increased rank")
        return dict(
            deletions=len(losses),
            rank_losses=sum(x > 0 for x in losses),
            worst_loss=max(losses, default=None),
        )

    game = summary(links_from_counts({k: v for k, v in counts.items() if k[2] != g}) for g in games)
    actor = summary({p: s for p, s in links.items() if p != q} for q in links)
    separated = {(p, t): {t} for p, sides in links.items() for t in sides}
    return dict(remove_game=game, remove_qb=actor, team_specific_qb=describe(teams, separated))


def contrasts(teams, counts, known):
    """Exact ranges under all assignments of the unverified first-unit weight."""
    if (
        any(not isinstance(w, Fraction) or w <= 0 for w in known.values())
        or sum(known.values()) > 1
    ):
        raise ValueError("invalid first-unit mass")
    links = links_from_counts(counts)
    labels = partition(teams, links)
    if not links:
        return {"block": "no_corroborated_dropbacks"}
    volume = Counter()
    for (p, _, _), n in counts.items():
        volume[p] += n
    group = {p: ("observed", labels[min(s)]) for p, s in links.items()}
    for p in known.keys() - links.keys():
        group[p] = ("isolated", p)

    def project(weights):
        out = Counter()
        for p, w in weights.items():
            out[group[p]] += w
        return out

    def invariant(mass):
        if sum(mass.values()) != 1:
            raise ValueError("incomplete assignment")
        totals = sum(mass[group[p]] == 1 for p in volume)
        pairs = sum(
            group[i] == group[j] and (volume[i] == volume[j] or mass[group[i]] == 1)
            for i, j in combinations(volume, 2)
        )
        return totals, pairs

    def bounds(assignments):
        totals, pairs = zip(*(invariant(m) for m in assignments), strict=True)
        return dict(
            invariant_totals=[min(totals), max(totals)], invariant_pairs=[min(pairs), max(pairs)]
        )

    first = project(known)
    missing = Fraction(1) - sum(first.values())

    def completions():
        if not missing:
            yield first
            return
        # A new isolated group attains the minimum. Concentrating the
        # missing mass on any one existing group covers every possible maximum.
        for g in set(group.values()) | {("unknown", None)}:
            assignment = first.copy()
            assignment[g] += missing
            yield assignment

    return dict(
        actors=len(volume),
        pairs=comb(len(volume), 2),
        known_groups=len(first),
        missing_first_mass=str(missing),
        isolated_listings=len(known.keys() - links.keys()),
        first=bounds(completions()),
        equal_positive=bounds([project({p: Fraction(1, len(volume)) for p in volume})]),
        opportunity=bounds([project({p: Fraction(n, volume.total()) for p, n in volume.items()})]),
    )
