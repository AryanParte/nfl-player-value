"""Check exact reductions, independent domains and strict parity on invented arrays."""

import unittest
from unittest.mock import patch

import numpy as np

from scripts import gradient_candidate as core, gradient_parity as probe
from nfl_value.control_variates import FittedControl


class Linear:
    def __init__(self, k):
        self.k = k

    def features(self, x, q):
        return x * self.k


class CandidateTests(unittest.TestCase):
    def test_own_basis_and_exact_original_component_reduction(self):
        rng = np.random.default_rng(1912)
        pairs = [
            (FittedControl(Linear(k), rng.normal(size=(3, 99)), {}), rng.normal(size=(5, 99)))
            for k in range(1, 5)
        ]
        for count in (4, 32, 256, 1024):
            x = rng.normal(size=(count, 3))
            q = np.zeros(count)
            y = rng.normal(size=(count, 99))
            grad = rng.normal(size=(count, 2))
            full = core.fit.residuals(x, q, y, grad, pairs[0][0], pairs)
            lean = core.residuals(x, q, y, grad, pairs)
            original = core.fit.quantities(full.mean(axis=0))[-1]
            actual = np.stack(np.split(lean.mean(axis=0), 4))
            self.assertEqual(actual.tobytes(), original.tobytes())
        with self.assertRaises(ValueError):
            core.residuals(x, q, y, grad, pairs[1:])

    def test_individual_changes_cannot_hide_in_average(self):
        parts = np.zeros((4, *core.SHAPE))
        first, digest = core.reduce_components(parts)
        parts[0, :, 0, 0] += 1
        parts[1, :, 0, 0] -= 1
        second, other = core.reduce_components(parts)
        self.assertEqual(first.tobytes(), second.tobytes())
        self.assertNotEqual(digest, other)
        with self.assertRaises(ValueError):
            core.reduce_components(parts[..., :75])
        parts[0, 0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            core.reduce_components(parts)

    def test_preserves_correction_and_mixture_weights(self):
        a = np.zeros(core.SHAPE)
        a[:, 0, 0] = 2
        a[:, 1, 0] = -4
        row = dict(coarse=a, correction=-a * 2, mixture_masses=[0.5, 0.25] + [1 / 24] * 6)
        c, d = core.totals(row)
        np.testing.assert_array_equal(c, 0)
        np.testing.assert_array_equal(d, 0)
        with self.assertRaises(ValueError):
            core.totals(dict(row, correction=a[:, :-1]))

    def test_diagnostic_charge_or_missing_work_is_invalid(self):
        charges = dict(core.CHARGES, search=12000)
        n = sum(charges.values())
        self.assertEqual(n, 159456)
        core.check_work(charges, n, 12000)
        for wrong in (
            dict(charges, holdout=8192),
            dict(charges, anchor=0, training=10240),
            dict(charges, search=13000),
        ):
            with self.assertRaises(ValueError):
                core.check_work(wrong, sum(wrong.values()), wrong["search"])

    def test_failures_stay_in_the_denominator(self):
        _, plan, p, _, _ = probe.inputs()
        with patch.object(core, "fit_protective_mixture", side_effect=ValueError("probe")):
            row = core.candidate((None, None, None), plan, p, 42, 500, 0)
        self.assertEqual((row["status"], row["stage"], row["calls"]), ("failed", "geometry", 0))
        with self.assertRaises(ValueError):
            core.equivalent(row, row)
        completed = dict(
            status="complete",
            sizes=dict(original=20, candidate=10),
            seconds=dict(original=11, candidate=9),
        )
        self.assertTrue(probe.decision({"a": completed})["passed"])
        for other in (
            row,
            dict(status="unattempted"),
            dict(completed, seconds=dict(original=5, candidate=10)),
        ):
            self.assertFalse(probe.decision({"a": completed, "b": other})["passed"])
