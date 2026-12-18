"""No fresh case outcomes in CI. Use exact residual functions and artificial decisions."""

from unittest import TestCase
from unittest.mock import patch

import numpy as np

from scripts import independent_training as fit, independent_study as study
from nfl_value.control_variates import FittedControl


class Linear:
    def __init__(self, multiplier):
        self.multiplier = multiplier

    def features(self, x, q):
        return self.multiplier * x


class IndependentTests(TestCase):
    def test_predictions_use_distinct_bases_and_average_before_ratios(self):
        x = np.arange(16.0).reshape(16, 1)
        dy = np.ones((1, 99))
        anchor = FittedControl(Linear(2), dy, {})
        pairs = [
            (FittedControl(Linear(k), k * dy, {}), np.vstack((dy, k * dy))) for k in range(1, 5)
        ]
        values = fit.residuals(x, np.zeros(len(x)), x @ (10 * dy), 2 * x, anchor, pairs)
        original, bases, gradients = fit.quantities(values)
        np.testing.assert_array_equal(original, 8 * x @ dy)
        for k in range(1, 5):
            np.testing.assert_array_equal(bases[k - 1], (10 - k**2) * x @ dy)
            np.testing.assert_array_equal(gradients[k - 1], (10 - 3 * k) * x @ dy)
        transform = np.eye(99)
        transform[0, 1] = -2
        transform[1, 1] = 4
        gate, risk = fit.diagnostics(values.reshape(2, 8, -1), transform, [0.5, 0.5], [2, 4])
        factor = np.var(np.arange(8)) * (0.25 / 2 + 0.25 / 4)
        self.assertAlmostEqual(gate["physical"][0], factor * 64)
        self.assertAlmostEqual(gate["gradient"][0], factor * 2.5**2)
        self.assertAlmostEqual(gate["gradient"][1], factor * 25)
        self.assertGreater(risk["gradient"]["single"][0], gate["gradient"][0])
        with self.assertRaises(ValueError):
            fit.quantities(values[:, :-1])

    def test_randomized_variance_uses_mass_weighted_scramble_totals(self):
        # Every group varies but contributions cancel between groups.
        values = np.zeros((64, 8, 9 * 99))
        values[:, 0] = np.arange(64)[:, None]
        values[:, 1] = -2 * values[:, 0]
        gate, risk, _ = fit.randomized(values, [0.5, 0.25] + [1 / 24] * 6, np.eye(99))
        self.assertEqual(gate["gradient"], [0] * 99)
        self.assertEqual(risk["physical"]["noise"], [0] * 99)
        with self.assertRaises(ValueError):
            fit.randomized(values[:-1], [1 / 8] * 8, np.eye(99))

    def test_distinct_training_domains_and_samples_required(self):
        def entropy(k):
            return [1, k, 0, 0]

        records = [dict(entropy=entropy(k), points=str(k)) for k in (2, 4, 5, 6, 7)]
        fit.verify_domains(records, entropy)
        for change in ({"entropy": entropy(2)}, {"points": "4"}):
            with self.assertRaises(ValueError):
                fit.verify_domains(records[:-1] + [{**records[-1], **change}], entropy)

    def test_small_denominator_breach_and_missing_trials_block_promotion(self):
        settings, plan, p, _, _ = study.plans()
        spec = dict(kind="curved")
        arm = dict(precision_passed=True, simultaneous_covered=True, wrong_endpoints_rejected=True)
        a, b = [1e-10] + [1.0] * 98, [1e-10] + [0.3] * 98
        rows = [
            study.previous.sketch(
                dict(
                    trial=j,
                    status="complete",
                    assessment=dict(physical=arm, gradient=arm),
                    holdout=dict(physical=a, gradient=b),
                )
            )
            for j in range(8)
        ]

        def passes():
            return study.summarize(rows, spec, settings, plan)["passed"]

        self.assertTrue(passes())
        b[0] = 1.2e-10
        self.assertFalse(passes())
        b[0] = 1e-10
        with patch.object(fit, "fit_protective_mixture", side_effect=ValueError("stopped")):
            failed = fit.comparison(None, None, None, plan, p, 1, 100, 2)
        self.assertEqual((failed["stage"], failed["calls"]), ("geometry", 0))
        rows[2] = study.previous.sketch(failed)
        self.assertFalse(passes())
        rows.pop()
        with self.assertRaises(ValueError):
            passes()
