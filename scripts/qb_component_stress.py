"""Separate local team/QB allocation changes from common benchmark effects."""

import json
import socket

import numpy as np
from scipy.sparse.csgraph import connected_components

from nfl_value.continuous_cli import load_context
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts.qb_allocation import TOL, check, distribution, scale_moments, stress
from scripts.qb_allocation_study import pinned, reconstruct
from scripts.qb_components import incidence
from scripts.qb_support_study import BENCHMARKS, PLAN, contrasts


def translations(d, matrix, counts, graph):
    """Lift each current component's unit shift into original coefficient space."""

    def block(prefix):
        return [i for i, name in enumerate(d.names) if name.startswith(prefix + "/")]

    qb, annual, team = block("qb"), block("innovation"), block("offense")
    vertices = annual + team
    groups, labels = connected_components(d.gram[np.ix_(vertices, vertices)], directed=False)
    current = sorted(
        (d.names[j], i) for i, j in enumerate(annual) if d.names[j].startswith("innovation/2026/")
    )
    active = np.unique(labels[[i for _, i in current]])
    if groups != len(graph.teams) or len(active) != graph.current_components:
        raise ValueError("component inventory changed")
    # For fixed annual totals, each persistent coefficient minimizes
    # b² + sum((total_year - b)²) at sum(total_year)/(years + 1).
    assignment = (labels[:, None] == active).astype(float)
    lookup = {d.names[j][3:]: index for index, j in enumerate(qb)}
    indices = [lookup[d.names[j].split("/", 2)[2]] for j in annual]
    shifts = np.zeros((len(d.names), len(active)))
    totals = np.zeros((len(qb), len(active)))
    np.add.at(totals, indices, assignment[: len(annual)])
    shifts[qb] = totals / (1 + np.bincount(indices, minlength=len(qb))[:, None])
    shifts[annual] = assignment[: len(annual)] - shifts[qb][indices]
    shifts[team] = -assignment[len(annual) :]
    check(d.x @ shifts, 0, "local fitted play movement")
    h = graph.shifts[:, active]
    check(matrix @ shifts, h, "local loadings")
    # Reconstruct observed membership from actual annual indicator counts.
    # Keep unobserved first units among the columns, outside the player rows.
    volume = d.gram.diagonal()[annual]
    observed = [i for _, i in current if volume[i] > 0]
    check(volume[observed], counts, "observed QB opportunity order")
    own = assignment[observed].astype(bool)
    for rows in np.split(h, len(BENCHMARKS)):
        weights = own - rows / counts[:, None]
        check(weights, np.broadcast_to(weights[0], weights.shape), "shared weights")
        check(weights.sum(axis=1), 1, "component weight total")
        if np.min(weights) < -TOL:
            raise ValueError("negative component weight")
    return active, shifts, own


def local_steps(d, matrix, counts, graph, fit, cells):
    active, shifts, own = translations(d, matrix, counts, graph)
    sigma, _ = scale_moments(fit["shape"], fit["scale"][:, 0])
    cost = np.stack([c["penalty"] for c in cells]) @ shifts**2
    expected = np.stack(
        [
            c["precision"]["qb"] * np.diag(graph.qb_precision_matrix)[active]
            + c["precision"]["offense"] * graph.teams[active]
            for c in cells
        ]
    )
    check(cost, expected, "local cost")
    if np.any(cost <= 0):
        raise ValueError("positive local precision required")
    step = (fit["weights"][:, 0] * sigma) @ (1 / np.sqrt(cost))
    return graph.shifts[:, active] * step, own


def diagnose(mean, bound, offsets, involved):
    if (
        offsets.shape != involved.shape
        or offsets.shape[0] != len(mean)
        or not np.isfinite(offsets).all()
        or np.any(abs(offsets) > bound[:, None] + TOL)
    ):
        raise ValueError("invalid local change or exceeds targeted bound")
    baseline = abs(mean) > TOL
    possible = baseline & (bound - abs(mean) > TOL)
    scenarios = np.column_stack([offsets, -offsets])
    flips = baseline[:, None] & ((mean[:, None] + scenarios) * np.sign(mean[:, None]) < -TOL)
    either = np.logical_or(*np.split(flips, 2, axis=1))
    local = either.any(axis=1)
    if np.any(local & ~possible):
        raise ValueError("local reversal outside targeted set")
    own = (either & involved).any(axis=1)
    peer = (either & ~involved).any(axis=1)
    return {
        "targets": len(mean),
        "baseline_ties": int((~baseline).sum()),
        "targeted": int(possible.sum()),
        "any_local": int(local.sum()),
        "via_own_group": int(own.sum()),
        "via_other_group": int(peer.sum()),
        "via_both": int((own & peer).sum()),
        "distributed_only": int((possible & ~local).sum()),
        "simultaneous": distribution(flips.sum(axis=0)),
    }


def evaluate(d, matrix, counts, graph, fit, cells):
    n = len(counts)
    i, j = np.triu_indices(n, 1)
    left, right = [np.concatenate([q + k * n for k in range(len(BENCHMARKS))]) for q in (i, j)]
    result = stress(d, matrix, graph, fit, cells, (left, right), int(np.argmax(counts)))
    shifts, involved = local_steps(d, matrix, counts, graph, fit, cells)
    in_pair = involved[i] | involved[j]
    evidence = {}
    for k, key in enumerate(BENCHMARKS):
        rows = slice(n * k, n * (k + 1))
        pairs = slice(len(i) * k, len(i) * (k + 1))
        offsets = shifts[rows]
        mean = result.mean[rows]
        delta = offsets[i] - offsets[j]
        check(delta[~in_pair & (counts[i] == counts[j])[:, None]], 0, "equal-volume peer movement")
        evidence[key] = {
            "signed": diagnose(mean, result.radius_one_ep[rows], offsets, involved),
            "pairs": diagnose(mean[i] - mean[j], result.pair_radius_one_ep[pairs], delta, in_pair),
        }
    return evidence


def run():
    design = pinned(
        "docs/QB_COMPONENT_STRESS.md",
        "e82ad19f89e573c0903ad703e6bdb6b430bd7f5dc960f6584ac8753f2c9c351b",
    )
    wrapper = json.loads(
        pinned(PLAN, "c3c344da3f999af64240fc69bb085ea49fc7aacfc43d9eefb25ebbf77d0da869")
    )
    plan = json.loads(
        pinned(
            "config/multiseason-v1.json",
            "2a79a33c04e9f193b8891bf289aca71abd6c79d9ca8fec6999ea347f815edd55",
        )
    )
    ctx = load_context(
        SnapshotStore("data/raw/source-snapshots"),
        SnapshotStore("data/derived/offensive-inputs"),
        SnapshotStore("data/derived/multiseason"),
        wrapper,
    )
    d, matrix, counts = contrasts(ctx)
    graph = incidence(ctx["rows"], d.names, matrix)
    fit, cells, _ = reconstruct(ctx, d, matrix, plan)
    return {
        "study": "qb-local-shift-v1",
        "ranking_ready": False,
        "design_sha256": sha256(design),
        "parent_report": wrapper["parent_report"],
        "groups": graph.current_components,
        "scenarios": 2 * graph.current_components,
        "summary_order": ["min", "median", "mean", "max"],
        "benchmarks": evaluate(d, matrix, counts, graph, fit, cells),
    }


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
