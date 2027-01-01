"""Synthetic credit estimands, exact risk controls and linked-team stress."""

from dataclasses import dataclass

import numpy as np
from scipy.linalg import cho_factor, cho_solve

from nfl_value.qb_math import Design, contrast
from scripts import qb_season_graph as graph

GROUPS = ("qb", "offense", "defense", "game")
ARMS = ("joint", "free_offense")


def agree(a, b, tolerance=1e-8):
    if not np.allclose(a, b, atol=tolerance, rtol=0) or not np.isfinite(a).all():
        raise ValueError("credit calculation does not reconcile")


@dataclass
class Population:
    names: dict
    index: dict
    counts: np.ndarray
    weights: dict
    contrasts: dict

    @classmethod
    def build(cls, cells, weights):
        names, index = {}, {}
        sizes = [row[-1] for row in cells]
        for j, group in enumerate(GROUPS):
            values, keys = np.unique([r[j] for r in cells], return_inverse=True)
            names[group] = [group + "/" + v for v in values.tolist()]
            index[group] = np.repeat(keys, sizes)
        labels = [n.split("/", 1)[1] for n in names["qb"]]
        counts = np.bincount(index["qb"])
        matrices = {}
        rates = {}
        for policy, w in weights.items():
            rates[policy] = np.array([w.get(p, 0) for p in labels])
            matrices[policy] = np.array(
                [contrast(names["qb"], p, int(n), w) for p, n in zip(labels, counts, strict=True)]
            )
            agree(matrices[policy].sum(axis=1), 0)
        agree(matrices["opportunity_weighted"].sum(axis=0), 0)
        return cls(names, index, counts, rates, matrices)

    def design(self, arm):
        if arm not in ARMS:
            raise ValueError("unknown credit model")
        # q, offense, opponent and game have one categorical level per row.
        # The free model includes a full set of offense indicators and no intercept.
        if arm == "joint":
            fixed = ["context/intercept"]
            groups = GROUPS
        else:
            fixed = self.names["offense"]
            groups = ("qb", "defense", "game")
        names = list(fixed)
        indices = []
        for group in groups:
            start = len(names)
            names.extend(self.names[group])
            indices.append(np.arange(start, len(names)))
        x = np.zeros((int(self.counts.sum()), len(names)))
        rows = np.arange(len(x))
        x[rows, 0 if arm == "joint" else self.index["offense"]] = 1
        for g, ids in zip(groups, indices, strict=True):
            x[rows, ids[self.index[g]]] = 1
        return Design(x, x.T @ x, names, groups, len(fixed), indices, [])


def totals(pop, rates):
    """Check weekly-additive point accounting by summing the plays in all games."""
    result = {}
    for key, matrix in pop.contrasts.items():
        base = pop.weights[key] @ rates
        delta = rates[pop.index["qb"]] - base
        agree(delta + base, rates[pop.index["qb"]])
        result[key] = matrix @ rates
        agree(result[key], np.bincount(pop.index["qb"], weights=delta))
    agree(result["opportunity_weighted"].sum(), 0)
    return result


def known_risk(pop, design, plan):
    """Exact MSE contributions in EP² for the linear known-variance estimator."""
    sd, noise = plan["simulation_effect_sd"], plan["simulation_noise_sd"]
    penalty = np.zeros(len(design.names))
    for g, ids in zip(design.groups, design.group_indices, strict=True):
        penalty[ids] = (noise / sd[g]) ** 2
    inverse = cho_solve(cho_factor(design.gram + np.diag(penalty)), np.eye(len(penalty)))
    qi = design.group_indices[design.groups.index("qb")]
    # Map the true effect of each group to fitted QB rates before benchmarking.
    rows = inverse[qi]
    response = rows @ design.gram
    maps = {g: response[:, ids] for g, ids in zip(design.groups, design.group_indices, strict=True)}
    if "offense" not in maps:
        maps["offense"] = response[:, : design.fixed_count]
        agree(maps["offense"], 0)
    maps["qb"] = maps["qb"] - np.eye(len(qi))
    pieces = {g: (m @ m.T) * sd[g] ** 2 for g, m in maps.items()}
    pieces["play_noise"] = noise**2 * rows @ design.gram @ rows.T
    target = noise**2 * inverse[np.ix_(qi, qi)]
    report = {}
    for name, c in pop.contrasts.items():
        covariances = {g: c @ v @ c.T for g, v in pieces.items()}
        agree(sum(covariances.values()), c @ target @ c.T, 1e-7)
        if "offense" not in design.groups:
            agree(c @ maps["offense"], 0)
        mse = {g: float(np.trace(m) / len(c)) for g, m in covariances.items()}
        report[name] = dict(
            components_mse=mse,
            team_only_rmse=float(np.sqrt(sum(v for g, v in mse.items() if g != "qb"))),
            portable_rmse=float(np.sqrt(sum(mse.values()))),
            portable_zero_rmse=float(sd["qb"] * np.sqrt(np.mean(np.sum(c**2, axis=1)))),
        )
    return report


def indistinguishable(pop, cells, sd):
    """Exactly the same play means can arise with either team or QB credit."""
    links = graph.links_from_counts({(q, t, g): n for q, t, _, g, n in cells})
    teams = {t for _, t, _, _, _ in cells}
    labels = graph.partition(teams, links)
    graph.verify(teams, links, labels)
    basis = {k: j for j, k in enumerate(sorted(set(labels.values())))}
    team = np.array([basis[labels[t]] for t in sorted(teams)])
    qb = np.array([basis[labels[min(links[p])]] for p in sorted(links)])
    if not np.array_equal(qb[pop.index["qb"]], team[pop.index["offense"]]):
        raise ValueError("credit shift changes play means")
    membership = np.eye(len(basis))[qb]
    risks = {}
    for name, c in pop.contrasts.items():
        distance = float(sd * np.sqrt(np.mean(np.sum((c @ membership) ** 2, axis=1))))
        risks[name] = dict(distance_ep=distance, worst_world_lower_bound_ep=distance / 2)
    return dict(components=len(basis), benchmarks=risks)
