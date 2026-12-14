"""Choose one complete estimator using independent training strata only."""

import numpy as np

from nfl_value.component_allocation import power_two
from scripts.transport_study import energy


def losses(arm, *, budget, minimum):
    """All three prior blocks, including their noncontiguous negative controls."""
    counts = arm["allocation"]["counts"]
    if not all(power_two(n) and n >= minimum for n in counts) or sum(counts) != budget:
        raise ValueError("complete allocated integration budget required")
    terms = arm["diagnostic"]["terms"]
    if any(
        np.shape(term[k]) != (99,)
        for term in terms
        for k in ("baseline", "adjustment", "minus_twice_covariance", "residual")
    ):
        raise ValueError("exactly 99 coordinates per component required")
    residual = energy(arm)["residual"]
    result = residual[:75].reshape(3, 25).sum(axis=1) + residual[75:].reshape(3, 8).sum(axis=1)
    if not np.isfinite(result).all():
        raise ValueError("finite losses required")
    return result


def choose(arms, *, budget, minimum):
    if set(arms) != {"baseline", "candidate"}:
        raise ValueError("both training representations required")
    scores = {a: losses(v, budget=budget, minimum=minimum) for a, v in arms.items()}
    better = scores["candidate"] < scores["baseline"]
    return dict(
        selected="candidate" if better.all() else "baseline",
        prior_losses={a: v.tolist() for a, v in scores.items()},
        strictly_better=better.tolist(),
    )


def cost(geometry_calls, plan, settings):
    """Charge both pilots and every selection row even for a physical fallback."""
    if type(geometry_calls) is not int or geometry_calls < 1:
        raise ValueError("positive geometry charge required")
    selection = 18 * settings["selection_nodes"]
    fitting = (
        geometry_calls
        + 2 * plan["training_nodes"]
        + 18 * plan["allocation_replicates"] * plan["allocation_component_nodes"]
        + selection
    )
    integration = plan["replicates"] * (
        plan["nodes_per_replicate"] + 2 * plan["correction_nodes_per_replicate"]
    )
    evaluation = 18 * settings["evaluation_nodes"]
    verification = selection + evaluation
    return dict(
        training=fitting,
        selection=selection,
        integration=integration,
        standalone=fitting + integration,
        evaluation=evaluation,
        verification=verification,
        total=fitting + integration + evaluation + verification,
    )
