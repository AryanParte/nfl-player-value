"""Exact training averages, covariance signs and counterexamples."""

from itertools import permutations, product
import unittest

import numpy as np

from scripts.training_risk import decompose

MASSES = [0.25, 0.75]
COUNTS = [2, 8]
POINTS = np.array([[-1, 1], [-2, 2]], float)
FACTOR = 5 / 16
B, U, A, V = np.array(
    [(0, 0, 0, 0), (1, 0, 1, 2), (2, 1, 1, -1), (2, 2, 1, 1), (1, 1, 2, 0)], float
).T


def functions(signs, b, u):
    slopes = b + u * np.array(signs)[:, None]
    offsets = slopes[:, None, None, :] * np.array([13, -5])[None, :, None, None]
    return offsets + slopes[:, None, None, :] * POINTS[None, :, :, None]


class TrainingRiskTests(unittest.TestCase):
    def compare(self, actual, expected):
        np.testing.assert_allclose(actual, FACTOR * expected, atol=1e-12, rtol=0)

    def test_exact_independent_signs_and_off_diagonal_products(self):
        values = []
        for signs in product([-1, 1], repeat=4):
            b, a = functions(signs, B, U), functions(signs, A, V)
            row = decompose(b, a, MASSES, COUNTS)
            values.append(row)
            for name, base, spread in (("physical", B, U), ("gradient", A, V)):
                slopes = base + spread * np.array(signs)[:, None]
                pairs = list(permutations(range(4), 2))
                cross = np.mean([slopes[i] * slopes[j] for i, j in pairs], axis=0)
                self.compare(row[name]["systematic"], cross)
                self.compare(row[name]["averaged"], slopes.mean(axis=0) ** 2)

        def check(key, expected):
            for field, target in expected.items():
                self.compare(np.mean([v[key][field] for v in values], axis=0), target)

        for name, base, spread in (("physical", B, U), ("gradient", A, V)):
            check(
                name,
                dict(
                    single=base**2 + spread**2,
                    noise=spread**2,
                    systematic=base**2,
                    averaged=base**2 + spread**2 / 4,
                ),
            )
        check(
            "change",
            dict(
                adjustment=(B - A) ** 2 + (U - V) ** 2,
                cross=-2 * (B * (B - A) + U * (U - V)),
                training_adjustment=(U - V) ** 2,
                training_cross=-2 * U * (U - V),
            ),
        )
        self.assertTrue(any(v["gradient"]["systematic"][1] < 0 for v in values))

    def test_copied_draws_hide_risk(self):
        observed = []
        for t in (-1, 1):
            x = functions([t] * 4, B, U)
            arm = decompose(x, x, MASSES, COUNTS)["physical"]
            self.compare(arm["noise"], 0)
            self.assertEqual(arm["single"], arm["averaged"])
            observed.append(arm["averaged"])
        self.compare(np.mean(observed, axis=0), B**2 + U**2)

    def test_malformed_inputs_and_nonfinite_draws(self):
        x = functions([-1, 1], B, U)
        for y in (x[:1], x[..., 0], x[:, :, :1], x[..., :0], x * np.nan):
            with self.assertRaises(ValueError):
                decompose(y, y, MASSES, COUNTS)
        with self.assertRaises(ValueError):
            decompose(x, x[:, ::-1, :, :1], MASSES, COUNTS)
        for m, n in (
            ([0, 1], COUNTS),
            ([0.5, 0.6], COUNTS),
            ([1], [2]),
            (MASSES, [0, 1]),
            (MASSES, [1, 1.1]),
            (MASSES, [True, False]),
        ):
            with self.assertRaises(ValueError):
                decompose(x, x, m, n)
