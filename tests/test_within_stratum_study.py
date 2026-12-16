"""Paired physical integration, signed diagnostics and fail-closed decisions."""

from copy import deepcopy
import unittest

import numpy as np

from nfl_value.component_allocation import component_integrals
from nfl_value.control_variates import FittedControl, GaussianControls
from scripts import within_stratum_study as study


class Mixture:
    mean = np.zeros(1)

    def components(self, method):
        return [(1 / 8, self.mean, np.eye(1), None)] * 8

    def logpdf(self, x, method):
        return -0.5 * (np.log(2 * np.pi) + x[:, 0] ** 2)


class PhysicalStudyTests(unittest.TestCase):
    def test_joint_draws_equal_two_separate_calls_at_half_the_cost(self):
        sampling = Mixture()
        basis = GaussianControls(sampling)
        fits = [FittedControl(basis, np.full((basis.width, 99), k), {}) for k in (-0.02, 0.05)]
        calls = []

        def coarse(x, q):
            calls.append(len(x))
            return x * np.linspace(-1, 1, 99)

        counts = [2, 4] * 4
        raw = study.integrate(
            coarse,
            lambda x, q: 2 * x * np.linspace(-1, 1, 99),
            sampling,
            fits,
            counts,
            [36, 5],
            dict(replicates=64, correction_nodes_per_replicate=32),
        )
        self.assertEqual(sum(calls), 64 * (sum(counts) + 32))
        for arm, fit in zip(study.ARMS, fits, strict=True):
            direct = component_integrals(
                coarse, sampling, entropy=[36, 5, 0], replicates=64, counts=counts, fitted=fit
            )
            np.testing.assert_allclose(
                raw["coarse"][arm], direct["controlled_components"], atol=1e-13
            )
        direct = component_integrals(
            coarse, sampling, entropy=[36, 5, 1], replicates=64, counts=[4] * 8
        )
        np.testing.assert_allclose(raw["correction"], direct["plain_components"], atol=1e-13)
        np.testing.assert_array_equal(
            raw["correction"],
            study.integrate(
                coarse,
                lambda x, q: 2 * x * np.linspace(-1, 1, 99),
                sampling,
                fits[::-1],
                counts,
                [36, 5],
                dict(replicates=64, correction_nodes_per_replicate=32),
            )["correction"],
        )

    def test_proxy_weights_centers_and_cross_term(self):
        h = np.array([[1.0], [3.0], [4.0], [10.0]])
        y = np.tile(h, (1, 99))
        fits = [FittedControl(None, np.full((1, 99), k), {}) for k in (0, 0.5)]
        terms = study.proxy(y, h, fits, 2 * np.eye(99), [0.25, 0.75], [2, 4])
        variance = 4 * (0.25**2 / 2 + 9 * 0.75**2 / 4)
        for k, scalar in dict(
            pooled=1, within=0.25, adjustment=0.25, minus_twice_covariance=-1
        ).items():
            np.testing.assert_allclose(terms[k], scalar * variance)

    def test_policy_does_not_allow_pooling_or_replacement(self):
        settings, plan, _, _ = study.plans()
        passing = dict(
            precision_passed=True, simultaneous_covered=False, wrong_endpoints_rejected=True
        )
        rows = [
            dict(
                status="complete",
                trial=j,
                assessment={k: passing.copy() for k in study.ARMS},
                holdout=dict(pooled=[1.0] * 99, within=[0.5] * 99),
            )
            for j in range(8)
        ]

        def decide(batch, kind="curved"):
            return study.summarize(batch, kind, settings, plan)["passed"]

        self.assertTrue(decide(rows))
        with self.assertRaises(ValueError):
            decide(rows[:-1])
        for field in ("precision_passed", "wrong_endpoints_rejected"):
            changed = deepcopy(rows)
            changed[3]["assessment"]["within"][field] = False
            self.assertFalse(decide(changed))
        for status in ("failed", "unattempted"):
            self.assertFalse(decide(rows[:-1] + [dict(trial=7, status=status)]))
        rows[0]["holdout"]["within"][0] = 0.7
        self.assertFalse(decide(rows))
        self.assertTrue(decide(rows, "mixture"))
        for row in rows:
            row["holdout"]["pooled"][98] = 0
        self.assertFalse(decide(rows, "mixture"))
        for row in rows:
            row["holdout"]["pooled"][98] = 0.4
        self.assertFalse(decide(rows, "mixture"))
