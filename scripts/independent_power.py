"""Binomial planning only. Uses no development scores or saved outcomes."""

import json

import numpy as np
from scipy.stats import binom

CASES = 8
WIDTH = 75
BATCH = 64


def plan(n):
    if type(n) is not int or n < 1:
        raise ValueError("positive requested trials required")
    hits = np.arange(n + 1)
    # P_0.90(X >= k) <= 0.05 iff the exact lower confidence limit is >= 0.90.
    passed = np.flatnonzero(binom.sf(hits - 1, n, 0.90) <= 0.05)
    cutoff = int(passed[0]) if len(passed) else n + 1
    bound = max(0.0, 1 - CASES * float(binom.cdf(cutoff - 1, n, 0.95)))

    def detection(tests):
        flagged = np.flatnonzero(binom.cdf(hits, n, 0.95) < 0.01 / tests)
        highest = int(flagged[-1]) if len(flagged) else -1
        return dict(
            max_flagged_hits=highest,
            power=float(binom.cdf(highest, n, 0.90)),
            size=float(binom.cdf(highest, n, 0.95)),
        )

    joint, marginal = detection(CASES), detection(CASES * WIDTH)
    return dict(
        trials_per_case=n,
        requested=n * CASES,
        joint=joint,
        marginal=marginal,
        minimum_hits=cutoff,
        floor_pass_lower_bound=bound,
        sufficient=joint["power"] >= 0.98 and marginal["power"] >= 0.95 and bound >= 0.95,
    )


def design():
    last = None
    for n in range(BATCH, 2049, BATCH):
        candidate = plan(n)
        if candidate["sufficient"]:
            return dict(selected=candidate, previous=last)
        last = candidate
    return dict(selected=None, previous=last)


if __name__ == "__main__":
    print(json.dumps(design(), indent=2, allow_nan=False))
