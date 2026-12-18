"""Risk drivers and rejections are properties of all coordinates."""

from copy import deepcopy
from unittest import TestCase
from unittest.mock import Mock

import numpy as np

from nfl_value.ingestion import json_bytes
from scripts import analyze_independent_training as analysis
from scripts.training_risk import decompose


def paired():
    z = np.array([1.0, -1.0])[None, None, :, None] * np.ones((4, 1, 2, 99))
    y = z.copy()
    # Training-only increase in mass 0, deterministic increase in mass 1.
    y[..., 0] *= np.array([0, 0, 2, 2])[:, None, None]
    y[..., 25] *= 1.25
    # A true zero needs to stay zero on the independent anchor gate.
    z[..., 50] = 0
    risks = decompose(z, y, [1.0], [1])
    return dict(
        point_risk=risks,
        holdout=dict(
            physical=risks["physical"]["averaged"], gradient=risks["gradient"]["averaged"]
        ),
    )


class RiskAuditTests(TestCase):
    def test_noise_loss_and_systematic_loss_are_distinct(self):
        summary, drivers = analysis.profile([paired()] * 8, "holdout", 1.1)
        self.assertEqual(len(drivers), 99)
        self.assertEqual(summary["mass0"]["driver"], "training")
        self.assertEqual(summary["mass1"]["driver"], "systematic")
        self.assertEqual(summary["mass2"]["normalizer"], 0)
        self.assertIsNone(summary["worst"])
        self.assertEqual(set(summary["breaches"]), {"25", "50"})
        self.assertAlmostEqual(summary["mass0"]["values"]["gradient_mean"], 1)
        self.assertAlmostEqual(summary["mass0"]["values"]["gradient"], 2)
        self.assertAlmostEqual(summary["mass0"]["values"]["delta_noise"], 4 / 3)
        self.assertAlmostEqual(summary["mass0"]["values"]["delta_systematic"], -1 / 3)

    def test_rejects_wrong_covariance_and_anchor_substitution(self):
        original = paired()
        for key in ("cross", "training_cross"):
            corrupted = deepcopy(original)
            corrupted["point_risk"]["change"][key][0] += 1
            with self.assertRaises(ValueError):
                analysis.profile([corrupted], "holdout", 1.1)
        for values in ([1.0] * 98, [float("nan")] * 99, original["holdout"]["physical"]):
            row = dict(original, holdout=dict(original["holdout"], gradient=values))
            with self.assertRaises(ValueError):
                analysis.profile([row], "holdout", 1.1)

    def test_six_pairs_reconstruct_raw_totals_with_distinct_component_weights(self):
        rng = np.random.default_rng(1801)
        coarse = rng.normal(size=(64, 8, 9 * 99))
        masses = np.arange(1, 9) / 36
        transform = np.eye(99)
        transform[0, 1] = -2
        _, risk, _ = analysis.fit.randomized(coarse, masses, transform)
        analysis.check_pairs(coarse, masses, transform, risk)
        # Changing one component can preserve the mean over fits but spoil their spread.
        coarse[:, 0, 5 * 99] += np.arange(64)
        coarse[:, 0, 6 * 99] -= np.arange(64)
        with self.assertRaises(ValueError):
            analysis.check_pairs(coarse, masses, transform, risk)

    def test_missing_trial_fails_even_with_complete_decision_label(self):
        settings, _, _, _, files = analysis.study.plans()
        fake = Mock()
        fake.read.return_value = json_bytes(
            dict(
                settings=settings, sources=files, objects={}, decision="eligible_for_powered_design"
            )
        )
        with self.assertRaisesRegex(ValueError, "identity"):
            analysis.analyze(fake, "a" * 64)
