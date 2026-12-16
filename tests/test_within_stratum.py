"""Finite checks from docs/WITHIN_STRATUM_IDENTITY.md."""

from itertools import product
import unittest

import numpy as np

from scripts.family_controls import fit_coefficients
from scripts.within_stratum import fit_shared


class Identity:
    def features(self, x, q):
        return x


class SharedControlTests(unittest.TestCase):
    def test_all_64_draws_preserve_signed_integrals_and_joint_covariance(self):
        m = np.array([0.25, 0.75])
        counts = [2, 4]
        offsets = np.array([-3, 1])
        h = (offsets[:, None] + [-1, 1]).reshape(-1, 1)
        means = np.array([[1, 0.05, 0.95, -5], [1, 0.05, 0.95, 3]])
        slopes = np.array([[0.2, -0.01, 0.21, 2], [0.2, -0.02, 0.22, -1]])
        y = np.repeat(means, 2, axis=0) + np.repeat(slopes, 2, axis=0) * [[-1], [1], [-1], [1]]
        ridge = 1e-6
        pooled, _ = fit_coefficients(Identity(), h, np.repeat(m / 2, 2), None, y, ridge)
        shared, info = fit_shared(h, y, m, counts, [2, 2], ridge)
        expected = (2 * slopes[0] + 9 * slopes[1]) / (11 * (1 + ridge))
        np.testing.assert_allclose(shared[0], expected, atol=1e-12, rtol=0)
        np.testing.assert_allclose(info["stratum_weights"], [2 / 11, 9 / 11])

        def enumerate_draws(beta):
            corrected = y - h * np.repeat(np.broadcast_to(beta, slopes.shape), 2, axis=0)
            samples = []
            for bits in product([0, 1], repeat=6):
                a = corrected[list(bits[:2])].mean(axis=0)
                b = corrected[2 + np.array(bits[2:])].mean(axis=0)
                samples.append(m[0] * a + m[1] * b)
            return np.array(samples)

        variances = []
        for beta in (0, pooled, shared):
            samples = enumerate_draws(beta)
            np.testing.assert_allclose(samples.mean(axis=0), m @ means, atol=1e-12, rtol=0)
            residual = slopes - beta
            covariance = np.cov(samples.T, ddof=0)
            predicted = residual.T @ np.diag(m**2 / counts) @ residual
            np.testing.assert_allclose(covariance, predicted, atol=1e-12, rtol=0)
            variances.append(covariance[3, 3])
            if np.isscalar(beta):
                self.assertLess(covariance[0, 1], 0)
            linear = samples[:, 2] - 0.95 * samples[:, 0]
            self.assertAlmostEqual(
                linear.var(),
                covariance[1, 1] + 0.05**2 * covariance[0, 0] - 0.1 * covariance[0, 1],
                places=12,
            )
        self.assertLess(variances[2], variances[1])
        self.assertAlmostEqual(enumerate_draws(slopes)[:, 3].mean() - (m @ means)[3], 2.25)

    def test_marginal_gain_can_hurt_dependent_pairs(self):
        z, r = np.array(list(product([-1, 1], repeat=2))).T
        h, y = (z + r)[:, None], (2 * z)[:, None]
        beta, _ = fit_shared(h, y, [1], [2], [4], 1e-6)
        residual = y - h @ beta
        self.assertLess(residual.var(), y.var())
        self.assertEqual(y.reshape(2, 2).mean(axis=0).var(), 0)
        self.assertAlmostEqual(residual.reshape(2, 2).mean(axis=0).var(), (1 / 1.000001) ** 2)

    def test_all_columns_against_augmented_least_squares(self):
        rng = np.random.default_rng(1612)
        x = rng.normal(size=(9, 2))
        h = np.column_stack([x, x[:, 0], np.full(9, 0.1)])
        y = rng.normal(size=(9, 99))
        sizes, counts, m = [3, 6], [32, 8], [0.5, 0.5]
        before = h.copy(), y.copy()
        beta, _ = fit_shared(h, y, m, counts, sizes, 1e-6)
        a, b = np.split(np.column_stack([h[:, :3], y]), [3])
        rows = np.vstack([(a - a.mean(0)) / np.sqrt(15), (b - b.mean(0)) * np.sqrt(0.8 / 6)])
        scale = np.linalg.norm(rows[:, :3], axis=0)
        design = rows[:, :3] / scale
        root_penalty = 0.001 * np.linalg.norm(design, ord=2)
        ref = np.linalg.lstsq(
            np.vstack([design, root_penalty * np.eye(3)]),
            np.vstack([rows[:, 3:], np.zeros((3, 99))]),
            rcond=None,
        )[0]
        np.testing.assert_allclose(beta[:3], ref / scale[:, None], atol=1e-9)
        np.testing.assert_array_equal(beta[3], 0)
        np.testing.assert_array_equal(h, before[0])
        np.testing.assert_array_equal(y, before[1])
        h[:3] += 5
        y[3:] -= 7
        shifted, _ = fit_shared(h, y, m, counts, sizes, 1e-6)
        np.testing.assert_allclose(shifted, beta, atol=1e-9)
        constant, _ = fit_shared(np.ones_like(h), y, m, counts, sizes, 1e-6)
        np.testing.assert_array_equal(constant, 0)

    def test_bad_inputs_fail(self):
        args = [np.ones((4, 2)), np.ones((4, 1)), [0.3, 0.7], [2, 4], [2, 2], 1e-6]
        for k, v in enumerate([[[np.inf]] * 4, [[np.nan]] * 4, [0.1, 0.2], [2, 0], [2, 3], 0]):
            with self.subTest(index=k), self.assertRaises(ValueError):
                fit_shared(*args[:k], v, *args[k + 1 :])
