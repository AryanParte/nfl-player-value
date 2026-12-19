"""Test-only geometries. No trial from the prospective comparison enters CI."""

import unittest
import numpy as np

from scripts.check_posterior_gradient import derivative
from scripts.family_targets import FamilyTarget
from scripts.gradient_family import GradientFamily
from scripts.within_stratum_study import plans


class GradientFamilyTests(unittest.TestCase):
    def test_priors_shear_and_signed_joint_responses(self):
        points = np.array([[0.1, -1.2, 0.4, 0.05], [1.6, 1.7, -0.5, 0.4], [-1.0, 0.5, 1.7, 0.4]])
        for kind in ("curved", "mixture"):
            t = FamilyTarget(
                dict(
                    kind=kind,
                    curvature=0.7 if kind == "curved" else 0.0,
                    means=[[0, 0, 0, 0], [1.0, -1.0, 0.5, 1.0]],
                    covariances=[np.eye(4), np.eye(4) + 0.15],
                    probabilities=[0.52, 0.48],
                ),
                plans()[-1],
            )
            truth = [
                dict(mean=np.zeros(8), sd=np.ones(8), low=np.full(8, -1.0), high=np.full(8, 2.0))
            ] * 3
            calc = GradientFamily(t, truth, 0.13)
            q = np.array([-2.0, -4.0, -5.0])
            y, h = calc.evaluate(points, q)
            perturbation = 1 + 0.13 * np.sin(points.sum(axis=1))
            expected = t.integrand(truth)(points, q) * perturbation[:, None]
            np.testing.assert_allclose(y, expected, rtol=1e-12, atol=1e-14)
            for b in range(3):

                def objective(x):
                    return t.latent_logpdf(t.inverse(x[None, :]), b)[0] + np.log1p(
                        0.13 * np.sin(x.sum())
                    )

                score = np.vstack([derivative(objective, x) for x in points])
                measured = h[:, b * 20 : b * 20 + 4] / expected[:, 25 * b, None]
                np.testing.assert_allclose(measured, score, rtol=0, atol=1e-7)
                linear = h[:, b * 20 + 4 : (b + 1) * 20] / expected[:, 25 * b, None]
                want = np.eye(4) + score[:, :, None] * points[:, None, :]
                np.testing.assert_allclose(linear, want.reshape(len(q), 16), rtol=0, atol=1e-7)
            with self.assertRaises(ValueError):
                GradientFamily(t, truth, 1)
