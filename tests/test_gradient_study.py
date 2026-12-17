"""Method slots, independent training, and the immutable paired decision."""

import unittest
from unittest.mock import patch

import numpy as np

from scripts import gradient_study as study
from scripts.gradient_comparison import TrainingMatrix, rename


class GradientStudyTests(unittest.TestCase):
    def test_new_columns_cannot_change_the_original_adjustment(self):
        rng = np.random.default_rng(1709)
        x = rng.normal(size=(45, 4))
        q = rng.normal(size=45)
        h = rng.normal(size=(45, 23))
        beta = rng.normal(size=(23, 99))
        combined = np.column_stack((h, rng.normal(size=(45, 60))))
        design = TrainingMatrix(x, q, combined)
        np.testing.assert_allclose(
            design.features(x, q) @ np.pad(beta, ((0, 60), (0, 0))), h @ beta, atol=1e-13
        )
        with self.assertRaises(ValueError):
            design.features(x[::-1], q)
        with self.assertRaises(ValueError):
            design.features(x, -q)

    def test_only_augmented_arm_can_pass_and_all_trials_required(self):
        settings, plan, _, _, _ = study.plans()

        def result(candidate_passes):
            rows = []
            for i in range(8):
                physical = dict(
                    precision_passed=not candidate_passes,
                    simultaneous_covered=True,
                    wrong_endpoints_rejected=True,
                )
                gradient = dict(physical, precision_passed=candidate_passes)
                rows.append(
                    study.sketch(
                        dict(
                            trial=i,
                            status="complete",
                            assessment=dict(physical=physical, gradient=gradient),
                            holdout=dict(physical=[1.0] * 99, gradient=[0.45] * 99),
                        )
                    )
                )
            return rows

        def summarize(rows):
            return rename(study.paired.summarize(rows, "curved", settings, plan))

        self.assertFalse(summarize(result(False))["passed"])
        rows = result(True)
        self.assertTrue(summarize(rows)["passed"])
        self.assertEqual(summarize(rows)["gradient"]["precise"], 8)
        rows[5] = study.sketch(dict(trial=5, status="failed"))
        self.assertFalse(summarize(rows)["passed"])

    def test_geometry_failure_is_retained(self):
        settings, plan, p, _, _ = study.plans()
        with patch(
            "scripts.gradient_comparison.fit_protective_mixture", side_effect=ValueError("stopped")
        ):
            row = study.comparison(None, None, None, plan, p, settings["base_seed"], 45, 0)
        self.assertEqual((row["status"], row["stage"], row["calls"]), ("failed", "geometry", 0))
