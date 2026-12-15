"""Two independent nets, paired across fitted representations for training only."""

import numpy as np

from nfl_value.component_allocation import power_two
from nfl_value.control_variates import METHOD
from nfl_value.two_level_reference import sampling_hash
from scripts.amortized_controls import ratio_transform
from scripts.paired_training_loss import paired_responses, shared_layout, variance_pair
from scripts.protected_transport import draw_component
from scripts.triangular_transport import array_hash

ARMS = ("baseline", "candidate")


def responses(function, models, reference, entropy, nodes):
    """Return two arrays per arm in original slot order. Never pool slot masses."""
    physical, base = models["baseline"]
    blend, joint = models["candidate"]
    parts = physical.components(METHOD)
    slots = shared_layout(parts, blend.parts)
    if (
        blend.mass != 0.5
        or blend.physical_count != 8
        or blend.physical is not physical
        or joint.basis.sampling is not blend
        or base.basis.sampling_sha256 != sampling_hash(physical)
        or not power_two(nodes)
        or nodes < 2
    ):
        raise ValueError("complete matched proposals and fitted controls required")
    transform = ratio_transform(reference, 8, 3)
    draws = {name: [] for name in ARMS}
    hashes = []
    for net in range(2):
        unique = [*parts[:7], *blend.parts[8:]]
        batches = [draw_component(part, [*entropy, net, j], nodes) for j, part in enumerate(unique)]
        x = np.vstack(batches[:7])
        xt = blend.mapping.forward(np.vstack(batches[7:]))
        hashes.append([array_hash(x), array_hash(xt)])
        q0, q, qt = physical.logpdf(x, METHOD), blend.logpdf(x), blend.logpdf(xt)
        raw = function(x, q0)
        p, b = paired_responses(raw, q0, q, base.adjustment(x, q0), joint.adjustment(x, q))
        mapped = np.asarray(function(xt, qt), float)
        if mapped.shape != (len(xt), 99) or p.shape != (len(x), 99):
            raise ValueError("all target coordinates required")
        joined = np.vstack([b, mapped - joint.adjustment(xt, qt)])
        for name, values, order in zip(ARMS, (p, joined), slots, strict=True):
            strata = (values @ transform).reshape(-1, nodes, 99)
            draws[name].append(strata[list(order)])
    if any(a == b for a, b in zip(*hashes, strict=True)):
        raise ValueError("training nets must have different randomizations")
    return draws, hashes


def weighted_losses(pair, masses, counts, plan):
    """Keep the original m²/n factors even when training points coincide."""
    a, b = pair
    m = np.asarray(masses, float)
    if (
        m.shape != (len(counts),)
        or not np.isfinite(m).all()
        or np.any(m <= 0)
        or abs(m.sum() - 1) > 1e-12
        or not all(power_two(n) and n >= plan["allocation_minimum_nodes"] for n in counts)
        or sum(counts) != plan["nodes_per_replicate"]
        or a.ndim != 3
        or a.shape != b.shape
        or (len(a), a.shape[2]) != (len(counts), 99)
    ):
        raise ValueError("complete normalized masses, allocations and 99 columns required")
    estimates = [variance_pair(x, y) for x, y in zip(a, b, strict=True)]
    return (m**2 / counts)[:, None] * estimates


def choose(losses):
    if set(losses) != set(ARMS):
        raise ValueError("both representations required")
    totals = {}
    for name, count in zip(ARMS, (8, 10), strict=True):
        v = np.asarray(losses[name], float)
        if v.shape != (count, 99) or not np.isfinite(v).all() or np.any(v < 0):
            raise ValueError("complete finite paired losses required")
        e = v.sum(axis=0)
        # Misplaced endpoints are stored after all three regular blocks.
        totals[name] = e[:75].reshape(3, 25).sum(axis=1) + e[75:].reshape(3, 8).sum(axis=1)
        if not np.isfinite(totals[name]).all():
            raise ValueError("nonfinite training total")
    better = totals["candidate"] < totals["baseline"]
    return dict(
        selected="candidate" if better.all() else "baseline",
        strictly_better=better.tolist(),
        prior_losses={k: v.tolist() for k, v in totals.items()},
    )


def selection(function, models, reference, counts, entropy, nodes, plan):
    """There is no argument for held-out diagnostics, target classes or true losses."""
    nets, hashes = responses(function, models, reference, entropy, nodes)
    original = [part[0] for part in models["baseline"][0].components(METHOD)]
    masses = {"baseline": original, "candidate": models["candidate"][0].masses}
    loss = {
        name: weighted_losses(nets[name], masses[name], counts[name], plan).tolist()
        for name in ARMS
    }
    return dict(
        entropy=entropy, nodes=nodes, point_hashes=hashes, weighted=loss, choice=choose(loss)
    )
