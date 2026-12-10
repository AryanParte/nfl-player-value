"""Independent distribution, integration, accounting and corruption references."""

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.special import ndtri
from scipy.stats import multivariate_normal, multivariate_t

from scripts import amortized_controls as controls, amortized_study as study


class AmortizedControlsTests(unittest.TestCase):
    def test_conditional_cdf_derivative_equals_independent_density_ratio(self):
        mean = np.array([0.3, -0.4, 0.1])
        scale = np.array([[1, 0.3, -0.2], [0.3, 2, 0.4], [-0.2, 0.4, 1.5]])
        order = [2, 0, 1]
        points = np.array([[0.1, -0.2, 0.5], [1.2, 0.7, -0.4], [-0.7, 0.3, 1.1]])
        for df in (None, 5):
            basis = controls.QuantileControls((1.0, mean, scale, df), order, [0.25, 0.5, 0.75])
            for j, coordinate in enumerate(order):
                h = 1e-5
                lo = points.copy()
                hi = points.copy()
                lo[:, coordinate] -= h
                hi[:, coordinate] += h
                observed = (basis.uniforms(hi)[:, j] - basis.uniforms(lo)[:, j]) / (2 * h)

                def density(count):
                    keep = order[:count]
                    if count == 0:
                        return np.ones(len(points))
                    args = (
                        dict(mean=mean[keep], cov=scale[np.ix_(keep, keep)])
                        if df is None
                        else dict(loc=mean[keep], shape=scale[np.ix_(keep, keep)], df=df)
                    )
                    distribution = multivariate_normal if df is None else multivariate_t
                    return distribution.pdf(points[:, keep], **args)

                np.testing.assert_allclose(
                    observed, density(j + 1) / density(j), rtol=2e-8, atol=2e-10
                )

    def test_piecewise_quadrature_proves_zero_means_and_negative_integral(self):
        knots = [0.125, 0.25, 0.5, 0.75, 0.875]
        basis = controls.QuantileControls((1.0, np.zeros(3), np.eye(3), None), [0, 1, 2], knots)
        nodes, weights = leggauss(2)
        u = []
        w = []
        edges = [0, *knots, 1]
        for lo, hi in zip(edges[:-1], edges[1:]):
            u.extend((lo + hi) / 2 + (hi - lo) / 2 * nodes)
            w.extend((hi - lo) / 2 * weights)
        indices = np.array(list(product(range(len(u)), repeat=3)))
        cube = np.asarray(u)[indices]
        weights = np.prod(np.asarray(w)[indices], axis=1)
        features = basis.features(ndtri(cube), np.zeros(len(cube)))
        np.testing.assert_allclose(weights @ features, 0, atol=4e-16)
        coefficient = np.linspace(-3, 2, basis.width)
        f = -7 + features @ coefficient
        self.assertAlmostEqual(float(weights @ f), -7, places=13)
        np.testing.assert_allclose(f - features @ coefficient, -7, atol=2e-15)
        self.assertEqual(
            controls.QuantileControls(
                (1.0, np.zeros(4), np.eye(4), None), [0, 2, 3, 1], knots
            ).width,
            240,
        )

    def fitted_example(self):
        rng = np.random.default_rng(75182)
        part = (1.0, np.array([0.3, -0.2]), np.array([[1, 0.2], [0.2, 2]]), 5)
        x = rng.normal(size=(256, 2))
        q = np.zeros(len(x))
        y = np.column_stack([-2 + x[:, 0] + x[:, 1] ** 2, 0.1 - x[:, 0] * x[:, 1]])
        basis, coef, record = controls.fit(
            part, x, q, y, order=[1, 0], knots=[0.25, 0.5, 0.75], ridge=1e-6, entropy=[75182, 0]
        )
        return part, x, q, y, basis, coef, record

    def test_ridge_matches_augmented_least_squares(self):
        _, x, q, y, basis, coef, _ = self.fitted_example()
        h = basis.features(x, q)
        h -= h.mean(axis=0)
        scale = np.sqrt(np.mean(h * h, axis=0))
        a = h / scale / np.sqrt(len(h))
        yc = (y - y.mean(axis=0)) / np.sqrt(len(y))
        penalty = 1e-6 * np.linalg.norm(a, ord=2) ** 2
        expected = (
            np.linalg.lstsq(
                np.vstack([a, np.sqrt(penalty) * np.eye(a.shape[1])]),
                np.vstack([yc, np.zeros((a.shape[1], y.shape[1]))]),
                rcond=None,
            )[0]
            / scale[:, None]
        )
        np.testing.assert_allclose(coef, expected, rtol=1e-7, atol=2e-8)

    def test_saved_fit_rejects_wrong_component_entropy_and_corrupt_coefficients(self):
        part, _, _, _, basis, coef, record = self.fitted_example()
        kwargs = dict(
            order=[1, 0],
            knots=[0.25, 0.5, 0.75],
            entropy=[75182, 0],
            nodes=256,
            ridge=1e-6,
            width=2,
        )
        restored, values = controls.restore(record, part, **kwargs)
        self.assertEqual(restored.component_sha256, basis.component_sha256)
        np.testing.assert_array_equal(values, coef)
        bad = deepcopy(record)
        bad["coefficients"][0][0] += 0.1
        with self.assertRaises(ValueError):
            controls.restore(bad, part, **kwargs)
        with self.assertRaises(ValueError):
            controls.restore(record, (*part[:3], 6), **kwargs)
        with self.assertRaises(ValueError):
            controls.restore(record, part, **{**kwargs, "entropy": [75182, 1]})

    def test_signed_covariance_and_component_masses_not_sample_fractions(self):
        z = np.arange(-3.5, 4.5)[:, None]
        terms = controls.variance_terms(z, 2 * z)
        variance = float(np.var(z))
        self.assertEqual(terms["residual"], [variance])
        self.assertEqual(terms["minus_twice_covariance"], [-4 * variance])
        row = dict(
            diagnostic_terms=[terms, controls.variance_terms(3 * z, -z)],
            mixture_masses=[0.2, 0.8],
            allocation={"counts": [8, 32]},
        )
        result = study.aggregate(row, "diagnostic_terms")
        self.assertAlmostEqual(
            float(result["residual"][0]), variance * (0.2**2 / 8 + 0.8**2 / 32 * 16)
        )
        bad = deepcopy(row)
        bad["diagnostic_terms"][0]["minus_twice_covariance"][0] = 0
        with self.assertRaises(ValueError):
            study.aggregate(bad, "diagnostic_terms")
        for counts in ([0, 32], [8], [8, -32]):
            with self.assertRaises(ValueError):
                study.aggregate({**row, "allocation": {"counts": counts}}, "diagnostic_terms")

    def test_own_mass_transform_preserves_normalizer_covariance_and_wrong_endpoints(self):
        mean = np.array([2, -4, 0.05, 1.95, 4, 8, 0.1, 3.9, 1, 3.2])
        matrix = controls.ratio_transform(mean, 1, 2)
        x = np.array([[3, -8, 0.07, 2.8, 5, 14, 0.2, 4.7, 1.3, 4.2]])
        actual = (x @ matrix)[0]
        self.assertAlmostEqual(actual[1], (-8 - (-4 / 2) * 3) / (2 * 0.01))
        self.assertAlmostEqual(actual[5], (14 - (8 / 4) * 5) / (4 * 0.01))
        self.assertAlmostEqual(actual[9], (4.2 - (3.2 / 4) * 5) / (4 * 0.001))
        self.assertAlmostEqual(actual[0], 1.5)
        self.assertLess(actual[1], 0)
        with self.assertRaises(ValueError):
            controls.ratio_transform(np.zeros(10), 1, 2)

    def test_incomplete_duplicate_and_adverse_coordinate_cannot_pass(self):
        plan = json.loads(Path(study.CONFIG).read_bytes())
        plan = {**plan, "targets": [20], "trials": 2}
        terms = dict(
            baseline=[4.0, 4.0],
            adjustment=[1.0, 1.0],
            minus_twice_covariance=[-4.0, -4.0],
            residual=[1.0, 1.0],
        )

        def row(j):
            return dict(
                trial=j,
                status="complete",
                diagnostic_terms=[deepcopy(terms)],
                mixture_masses=[1.0],
                allocation={"counts": [32]},
                prospective_standalone_target_calls=150000,
            )

        rows = [row(0), row(1)]
        self.assertTrue(study.summarize({"20": rows}, plan)["20"]["feasibility_passed"])
        rows[1] = dict(trial=1, status="unattempted", error="storage limit")
        self.assertFalse(study.summarize({"20": rows}, plan)["20"]["feasibility_passed"])
        with self.assertRaises(ValueError):
            study.summarize({"20": [row(0), row(0)]}, plan)
        rows = [row(0), row(1)]
        for r in rows:
            r["diagnostic_terms"][0]["minus_twice_covariance"] = [-5.0, 0.0]
            r["diagnostic_terms"][0]["residual"] = [0.0, 5.0]
        self.assertFalse(study.summarize({"20": rows}, plan)["20"]["feasibility_passed"])

    def test_frozen_plan_and_unattempted_identity_are_enforced(self):
        plan = json.loads(Path(study.CONFIG).read_bytes())
        study.require_plan(plan)
        with self.assertRaises(ValueError):
            study.require_plan({**plan, "relative_ridge": 1e-5})
        row = dict(**study.identity(plan, 20, 0), status="unattempted", error="storage limit")
        study.validate(row, None, plan, None, 20, 0)
        with self.assertRaises(ValueError):
            study.validate({**row, "work": {"total": 1}}, None, plan, None, 20, 0)
        with self.assertRaises(ValueError):
            study.validate(row, None, plan, None, 20, 1)

    def test_failure_diagnosis_keeps_projection_floor_and_requested_denominator(self):
        from scripts.analyze_amortized_controls import diagnose_rows

        z = np.arange(-3.5, 4.5)[:, None]
        train = controls.variance_terms(z, 0.5 * z)
        diagnostic = controls.variance_terms(z, -z)
        row = dict(
            status="complete",
            mixture_masses=[1.0],
            allocation={"counts": [32]},
            training_terms=[train],
            diagnostic_terms=[diagnostic],
            training_floor=[dict(projection_residual_energy=[0.0])],
        )
        result = diagnose_rows([row])
        self.assertAlmostEqual(result["training_residual_ratio"], 0.25)
        self.assertAlmostEqual(result["training_projection_floor_ratio"], 0.0)
        self.assertAlmostEqual(result["diagnostic_residual_ratio"], 4.0)
        self.assertGreater(result["signed_total_terms"]["minus_twice_covariance"], 0.0)
        self.assertEqual(result["prior_functional_groups"]["0/mass"]["diagnostic_ratio"], 4.0)
        incomplete = diagnose_rows([row, dict(status="unattempted", error="storage limit")])
        self.assertFalse(incomplete["complete_denominator_analysis_available"])
        self.assertNotIn("diagnostic_residual_ratio", incomplete)


if __name__ == "__main__":
    unittest.main()
