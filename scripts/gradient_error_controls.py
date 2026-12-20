"""Enumerate the fixed symmetric and rare-jump coverage controls without sampling."""

from fractions import Fraction
from math import comb, sqrt

import numpy as np
from scipy.stats import t

from nfl_value.replicated_reference import confidence_sets

N = 64
WIDTH = 75
TRUTH = 0.025
SIGMA = 0.01


def control(p):
    """Exact count weights, floating critical values and the real Fieller solver."""
    levels = (0.05 / 2, 0.05 / (2 * WIDTH))
    critical = t.isf(levels, N - 1)
    hits = [Fraction(0), Fraction(0)]
    probability = mse = variance = Fraction(0)
    q = 1 - p
    for k in range(N + 1):
        weight = comb(N, k) * p**k * q ** (N - k)
        probability += weight
        error_sq = (Fraction(k, N) - p) ** 2 / (p * q)
        se_sq = Fraction(k * (N - k), N**2 * (N - 1)) / (p * q)
        mse += weight * error_sq
        variance += weight * se_sq

        samples = np.zeros((N, WIDTH))
        samples[:, 0] = 1
        samples[:, 9] = TRUTH + SIGMA * ((np.arange(N) < k) - float(p)) / sqrt(float(p * q))
        if np.any((samples[:, 9] < 0) | (samples[:, 9] > 1)):
            raise ValueError("invalid probability response")
        for j, simultaneous in enumerate([False, True]):
            bounds = confidence_sets(samples, [-1] + [0] * (WIDTH - 1), simultaneous=simultaneous)
            included = bounds["low"][9] <= TRUTH <= bounds["high"][9]
            direct = float(error_sq) <= critical[j] ** 2 * float(se_sq)
            if included != direct:
                raise ValueError("Fieller and analytic count test differ")
            if included:
                hits[j] += weight
    if probability != 1 or mse != variance or mse != Fraction(1, N):
        raise ValueError("exact control moments disagree")
    return dict(
        p=float(p),
        mse=float(mse) * SIGMA**2,
        reported=float(variance) * SIGMA**2,
        no_jump=float(q**N),
        marginal=float(hits[0]),
        simultaneous_component=float(hits[1]),
    )


def controls():
    return {"symmetric": control(Fraction(1, 2)), "rare": control(Fraction(1, 40))}
