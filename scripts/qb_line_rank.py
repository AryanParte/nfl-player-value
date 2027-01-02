"""Exact estimability of listed-line differences under two nuisance designs."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from math import comb, isclose

import numpy as np

from scripts import qb_season_graph as graph


def reduce_row(row, basis):
    """Subtract known pivot rows from a sparse vector, without floating cutoffs."""
    work = {key: Fraction(value) for key, value in row.items() if value}
    for pivot, direction in basis.items():
        if scale := work.get(pivot):
            for key, value in direction.items():
                work[key] = work.get(key, 0) - scale * value
                if not work[key]:
                    del work[key]
    return work


def fit_structure(observations, players, *, opponents):
    # Column order matters for reading the prefix rank. Index QB/team and
    # optional opponent intercepts first. Then add the five player columns.
    pairs = sorted({(q, t) for q, t, _, _ in observations})
    sides = sorted({o for _, _, o, _ in observations}) if opponents else []
    nuisance = len(pairs) + len(sides)
    columns = {p: nuisance + i for i, p in enumerate(players)}
    design = np.zeros((len(observations), nuisance + len(players)))
    basis = {}
    for i, (qb, team, other, ids) in enumerate(observations):
        row = {pairs.index((qb, team)): 1}
        if opponents:
            row[len(pairs) + sides.index(other)] = 1
        row.update({columns[p]: 1 for p in ids})
        design[i, list(row)] = 1
        reduced = reduce_row(row, basis)
        if reduced:
            pivot = min(reduced)
            basis[pivot] = {k: v / reduced[pivot] for k, v in reduced.items()}

    baseline = sum(k < nuisance for k in basis)
    if observations and (
        np.linalg.matrix_rank(design[:, :nuisance]) != baseline
        or np.linalg.matrix_rank(design) != len(basis)
    ):
        raise ValueError("line contrast ranks disagree")

    # Two coefficients have an estimable difference iff their unit vectors
    # have identical remainders modulo the design row space.
    signature = {p: tuple(sorted(reduce_row({j: 1}, basis).items())) for p, j in columns.items()}
    count = sum(comb(n, 2) for n in Counter(signature.values()).values())
    return dict(
        nuisance_rank=baseline, extra_rank=len(basis) - baseline, estimable_pairs=count
    ), signature


def comparisons(lines, cells):
    groups = defaultdict(set)
    observations = []
    for q, t, o, g, _ in cells:
        ids = frozenset(lines[t, g].ids)
        if ids:
            groups[q, t].add(ids)
            observations.append((q, t, o, ids))
    players = sorted({p for *_, ids in observations for p in ids})
    swaps = set()
    for units in groups.values():
        for a, b in combinations(units, 2):
            if len(a ^ b) == 2:
                swaps.add(tuple(sorted(a ^ b)))
    known, sig = fit_structure(observations, players, opponents=False)
    adjusted, adjusted_sig = fit_structure(observations, players, opponents=True)
    if any(sig[p] != sig[q] for p, q in swaps):
        raise ValueError("direct swap should be estimable with known offsets")
    if any(
        adjusted_sig[p] == adjusted_sig[q] and sig[p] != sig[q] for p, q in combinations(players, 2)
    ):
        raise ValueError("adding nuisance terms cannot identify a new line difference")
    return dict(
        players=len(players),
        pairs=comb(len(players), 2),
        rows=len(observations),
        direct_swaps=len(swaps),
        known_offsets=known,
        opponent_intercepts=adjusted,
    )


def shifts(cells, weights):
    """Additional teammate regressors can stay fixed in every old null direction."""
    counts = {(q, t, g): n for q, t, _, g, n in cells}
    if not counts or len(counts) != len(cells):
        raise ValueError("missing or duplicate QB workload")
    links = graph.links_from_counts(counts)
    teams = {t for _, t, _ in counts}
    labels = graph.partition(teams, links)
    graph.verify(teams, links, labels)
    membership = {q: labels[min(sides)] for q, sides in links.items()}
    for component in set(labels.values()):
        if any((membership[q] == component) != (labels[t] == component) for q, t, _ in counts):
            raise ValueError("fitted mean changed under component shift")

    sensitive = {}
    for name, w in weights.items():
        if (
            not w.keys() <= links.keys()
            or any(not x > 0 for x in w.values())
            or not isclose(sum(w.values()), 1)
        ):
            raise ValueError("invalid comparison mass")
        # A signed season contrast cancels every shift exactly only when
        # all benchmark mass lies in this QB's component. Workloads are positive.
        occupied = {membership[q] for q in w}
        sensitive[name] = sum(occupied != {c} for c in membership.values())
    return dict(components=len(set(labels.values())), players=len(links), affected=sensitive)
