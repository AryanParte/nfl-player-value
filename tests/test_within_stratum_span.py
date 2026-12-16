"""Exact weighted projection and an outcome orthogonal to the controls."""

import unittest
import numpy as np
from scripts.within_stratum_span import project


class SpanTests(unittest.TestCase):
    def test_unequal_weights_and_offsets(self):
        h = np.array([1.0, 3.0, 7.0, 9.0])[:, None]
        signed = np.array([-9.0, -7.0, 5.0, 3.0])
        residuals = np.column_stack([signed, 4 * h[:, 0], np.full(4, 5.0)])
        a, b, error = project(h, residuals, [0.25, 0.75], [2, 4])
        # Two opposing slopes +1 and -1. Weighted projection leaves
        # 4ab/(a+b) with weights a = 2/64 and b = 9/64.
        np.testing.assert_allclose(a, [11 / 64, 16 * 11 / 64, 0])
        np.testing.assert_allclose(b, [4 * 2 * 9 / (11 * 64), 0, 0], atol=1e-13)
        self.assertLess(error, 1e-10)
        with self.assertRaises(ValueError):
            project(h, residuals[:-1], [0.25, 0.75], [2, 4])

    def test_orthogonal_response_remains_intact(self):
        h = np.array([-1.0, 1.0, -1.0, 1.0])[:, None]
        residuals = np.array([-3.0, -3.0, 3.0, 3.0])[:, None]
        a, b, _ = project(h, residuals, [1], [4])
        np.testing.assert_allclose(a, b)
        np.testing.assert_allclose(b, [9 / 4])
