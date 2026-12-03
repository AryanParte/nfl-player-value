"""A log-density constant cannot change a normalized posterior distribution."""

import unittest

import numpy as np

from nfl_value.continuous_math import normal_logpdf
from nfl_value.mode_proposal import Work
from nfl_value.protective_mixture import fit_protective_mixture
from nfl_value.tail_controls import tail_proposal
from test_confirmation_study import fixture


class LogScaleTests(unittest.TestCase):
    def test_raw_negative_scale_fails_and_fixed_center_removes_constant(self):
        p, _ = fixture()
        initial = tail_proposal()
        entropy = [2026120201, 0, 0, 0]

        def base(x):
            return normal_logpdf(np.atleast_2d(x), np.zeros(4), np.eye(4))

        with self.assertRaisesRegex(ValueError, "positive finite mass-pilot"):
            fit_protective_mixture(
                lambda x: base(x) - 100000, initial, entropy=entropy, plan=p, work=Work(p)
            )
        points = np.array([[0, 0, 0, 0], [1, -1, 2, -2], [3, 0, -2, 1]], float)
        expected = base(points) - base(initial.mean)[0]
        for constant in (0, -100000, 100000):
            with self.subTest(constant=constant):
                center = float(base(initial.mean)[0] + constant)
                centered = lambda x: base(x) + constant - center
                np.testing.assert_allclose(centered(points), expected, rtol=0, atol=1e-9)
                work = Work(p)
                work.charge("density_scale", 1)
                sampling = fit_protective_mixture(
                    centered, initial, entropy=entropy, plan=p, work=work
                )
                masses = [c[0] for c in sampling.components("stabilized-mixture")]
                self.assertAlmostEqual(sum(masses), 1)
                self.assertTrue(np.all(np.isfinite(masses)))
                self.assertGreater(min(masses), 0)
                self.assertGreater(work.total, 1)


if __name__ == "__main__":
    unittest.main()
