"""Exhaustive two-net calculations on the preregistered four-atom examples."""

from itertools import product
import unittest

import numpy as np

from scripts.paired_training_loss import variance_pair, shared_layout, paired_responses


class PairedLossTests(unittest.TestCase):
    def test_all_net_pairs_and_both_covariance_signs(self):
        x = np.array([[0.0, 1], [0.0, -1], [0.0, 1], [2.0, -1]])
        y = x[[2, 3, 0, 1]]

        def losses(values):
            nets = values.reshape(2, 2, 2)
            loss = np.stack([variance_pair(a, b) for a, b in product(nets, repeat=2)])
            np.testing.assert_allclose(loss.mean(axis=0), np.var(values, axis=0))
            return loss.sum(axis=1)

        original = losses(x)
        self.assertEqual(original.mean(), 1.75)
        self.assertEqual(x.reshape(2, 2, 2).var(axis=1).sum(axis=1).mean(), 1.5)
        for candidate, paired, independent in ((2 * x, 1.6875, 3.1875), (y, 0.5, 0.375)):
            other = losses(candidate)
            self.assertEqual(np.var(other - original), paired)
            self.assertEqual(np.var([b - a for a, b in product(original, other)]), independent)
            self.assertAlmostEqual(independent - 2 * np.cov(original, other, ddof=0)[0, 1], paired)
        with self.assertRaises(ValueError):
            variance_pair(x, x[:2])

    def test_two_domains_reuse_only_equal_laws_without_pooling_masses(self):
        parts = [(0.125, np.array([float(j)]), np.eye(1), None) for j in range(8)]
        parts[7] = parts[3]
        combined = [(0.0625, m, c, d) for _, m, c, d in parts] + [
            (0.45, np.zeros(1), np.eye(1), None),
            (0.05, np.zeros(1), np.eye(1), 5),
        ]
        a, b = shared_layout(parts, combined)
        self.assertEqual(b[:8], a)
        self.assertEqual(a[3], a[7])
        self.assertEqual(2 * 128 * len(set(a + b)), 2304)
        self.assertEqual(len(b), 10)
        for k in (3, 7, 0):
            damaged = combined.copy()
            damaged[k] = (0.0625, np.ones(1) * 13, np.eye(1), None)
            with self.assertRaises(ValueError):
                shared_layout(parts, damaged)
        parts[7] = parts[2]
        combined[7] = combined[2]
        with self.assertRaises(ValueError):
            shared_layout(parts, combined)

    def test_shared_signed_numerators_match_direct_density_and_control_evaluation(self):
        q0 = np.array([0.25, 0.75])
        q = 0.5 * (q0 + np.array([0.85, 0.15]))
        f = np.array([[-3.0, 1.0], [1.0, -5.0]])
        a = np.array([[3.0, -3.0], [-1.0, 1.0]])
        b = np.array([[1.0, -2.0], [-1.0, 2.0]]) / q[:, None]
        raw = f / q0[:, None]
        p, t = paired_responses(raw, np.log(q0), np.log(q), a, b)
        np.testing.assert_allclose(p, raw - a)
        np.testing.assert_allclose(t, f / q[:, None] - b)
        np.testing.assert_allclose(q @ t, q0 @ p)
        self.assertFalse(np.allclose(t, p * (q0 / q)[:, None] - b))
        with self.assertRaises(ValueError):
            paired_responses(raw, np.log(q0), np.log(q0 / 3), a, b)
