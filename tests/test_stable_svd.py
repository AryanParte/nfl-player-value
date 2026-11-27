"""Independent decomposition identities; corrupt fallbacks never become fits."""

from unittest import TestCase
from unittest.mock import patch

import numpy as np
from scipy import linalg

from nfl_value.stable_svd import control_svd


class StableSVDTests(TestCase):
    def test_success_preserves_original_factors_exactly(self):
        a = np.array([[1, 2, 3], [-4, 5, -6], [7, 8, 9], [1, 2, 3]], float)
        expected = np.linalg.svd(a, full_matrices=False)
        actual = control_svd(a)
        for x, y in zip(actual[:3], expected):
            np.testing.assert_array_equal(x, y)
        self.assertEqual(actual[3], dict(driver="numpy_gesdd", fallback=False))

    def test_fallback_known_rank_deficient_zero_and_extreme_scale(self):
        matrices = [np.diag([4.0, 2.0, 0.0]), np.zeros((4, 3))]
        column = np.array([1, -2, 3, -4], float)
        rank_one = np.column_stack([column, -2 * column, np.zeros(4)])
        matrices.extend([rank_one, rank_one * 1e250, rank_one * 1e-250])
        for a in matrices:
            with patch(
                "numpy.linalg.svd", side_effect=np.linalg.LinAlgError("primary failed")
            ) as primary:
                u, s, vt, record = control_svd(a)
            primary.assert_called_once()
            self.assertEqual(record["driver"], "scipy_gesvd")
            self.assertTrue(record["fallback"])
            for error in record["verification"].values():
                self.assertLessEqual(error, record["tolerance"])
            scale = np.max(np.abs(a)) or 1
            np.testing.assert_allclose((u * (s / scale)) @ vt, a / scale, atol=2e-14)
            if a is matrices[0]:
                np.testing.assert_allclose(s, [4, 2, 0], atol=1e-14)
            if a is rank_one:
                self.assertAlmostEqual(s[0], np.sqrt(150), places=12)
                np.testing.assert_allclose(s[1:], 0, atol=1e-14)

    def test_invalid_inputs_and_corrupt_or_failed_fallback_do_not_retry(self):
        for a in ([], [1, 2], np.zeros((0, 2)), [[np.nan]], [[np.inf]]):
            with self.assertRaisesRegex(ValueError, "finite nonempty"):
                control_svd(a)
        a = np.array([[1, 2], [3, 4], [5, 6]], float)
        u, s, vt = linalg.svd(a, full_matrices=False, lapack_driver="gesvd")
        corrupt = [
            (u * 2, s, vt),
            (u, -s, vt),
            (u, s[::-1], vt),
            (u[:, :1], s, vt),
            (u, s * np.nan, vt),
            (u, s, vt * 2),
        ]
        for factors in corrupt:
            with (
                patch("numpy.linalg.svd", side_effect=np.linalg.LinAlgError("primary")),
                patch("nfl_value.stable_svd.linalg.svd", return_value=factors) as fallback,
                self.assertRaisesRegex(ValueError, "SVD"),
            ):
                control_svd(a)
            fallback.assert_called_once()
        with (
            patch("numpy.linalg.svd", side_effect=np.linalg.LinAlgError("primary")),
            patch(
                "nfl_value.stable_svd.linalg.svd", side_effect=np.linalg.LinAlgError("fallback")
            ) as fallback,
            self.assertRaisesRegex(np.linalg.LinAlgError, "fallback"),
        ):
            control_svd(a)
        fallback.assert_called_once()
