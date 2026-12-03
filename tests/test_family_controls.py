"""Independent identities and failure paths for full-family training controls."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

import numpy as np
from scipy.integrate import quad_vec
from scipy.special import ndtr
from scipy.stats import norm

from nfl_value.component_allocation import component_integrals
from nfl_value.control_variates import training_points
from nfl_value.ingestion import json_bytes, sha256
from scripts.family_controls import (
    choose_basis,
    fit_coefficients,
    fit_family,
    restore_family,
    select_columns,
)
from test_endpoint_controls import AnalyticProposal


def policies():
    return (
        json.loads(Path("config/repaired-work-preflight-v1.json").read_bytes()),
        json.loads(Path("config/family-control-preflight-v1.json").read_bytes()),
    )


def integrand(points, logq):
    z = (points[:, 0] + 1) / 1.2
    weight = np.exp(norm.logpdf(points[:, 0], -1, 1.2) - logq)
    blocks = []
    for b, mass in enumerate((1, 7)):
        location = np.column_stack([-2 + z, -3 - z, -0.5 + 0.2 * z])
        slopes = np.array([0.2, -0.8, 1.3])
        low = ndtr(-1.5 + b * 0.3 + z[:, None] * slopes)
        high = ndtr(1.5 - b * 0.3 + z[:, None] * slopes)
        blocks.append(
            mass * weight[:, None] * np.column_stack([np.ones(len(z)), location, low, high])
        )
    return np.column_stack(blocks)


class FamilyControlTests(unittest.TestCase):
    def test_rank_revealing_selection_retains_late_columns_and_handles_aliases(self):
        x = np.linspace(-1, 1, 101)
        w = np.ones(len(x)) / len(x)
        h = np.column_stack([np.ones(len(x)), x, x, x * x, x * x * x, np.zeros(len(x))])
        r = select_columns(h, w, 8, 1e-12)
        self.assertEqual(r["indices"], [1, 3, 4])
        self.assertEqual(select_columns(np.ones((101, 3)), w, 8, 1e-12)["indices"], [])
        for bad in (np.zeros(101), np.full(101, -1), w * np.nan):
            with self.assertRaises(ValueError):
                select_columns(h, bad, 8, 1e-12)

    def test_selected_controls_integrate_to_zero_under_student_mixture(self):
        q = AnalyticProposal()
        _, settings = policies()
        points, weights = training_points(q, [8140], 256)
        directions = np.array(
            [[[b, a] for b, a in [(-1, 0.3), (0.5, -0.8), (2, 1.3), (-0.5, 2)]]] * 2
        )
        basis, selected = choose_basis(
            q, directions, points, weights, q.logpdf(points, "stabilized-mixture"), settings
        )
        self.assertTrue(all(len(v["indices"]) <= 4 for v in selected))

        def f(x):
            p = np.array([[x]])
            logq = q.logpdf(p, "stabilized-mixture")
            return basis.features(p, logq)[0] * np.exp(logq[0])

        value, error = quad_vec(f, -np.inf, np.inf, epsabs=1e-10, epsrel=1e-10)
        self.assertLess(error, 1e-8)
        np.testing.assert_allclose(value, 0, atol=3e-10)

    def test_full_prior_membership_own_mass_frozen_fit_and_negative_integrals(self):
        q = AnalyticProposal()
        p, settings = policies()
        p["training_nodes"] = 512
        calls = []

        def f(x, logq):
            calls.append(len(x))
            return integrand(x, logq)

        fitted = fit_family(
            f,
            q,
            entropy=[8141],
            plan=p,
            settings=settings,
            contrasts=3,
            blocks=2,
            arm="full_family",
        )
        self.assertEqual(calls, [512])
        record = fitted.record()
        pool = record["family_basis"]
        self.assertEqual(len(pool["identities"]), 12)
        self.assertEqual(pool["mapping"][1]["mass"], 10)
        frozen = json_bytes(record)
        reconstructed = restore_family(
            record, q, entropy=[8141], plan=p, settings=settings, contrasts=3, blocks=2, width=20
        )
        self.assertEqual(json_bytes(reconstructed.record()), frozen)
        raw = component_integrals(
            f, q, entropy=[8142], replicates=16, counts=[256, 256], fitted=fitted
        )
        self.assertEqual(json_bytes(fitted.record()), frozen)
        means = raw["controlled"].mean(axis=0)
        np.testing.assert_allclose(means[[0, 10]], [1, 7], atol=1e-4)
        np.testing.assert_allclose(means[[1, 2, 3]], [-2, -3, -0.5], atol=1e-4)
        self.assertTrue(np.all(raw["controlled"][:, [1, 2, 3, 11, 12, 13]] < 0))

        def rescaled(x, logq):
            y = integrand(x, logq)
            # Exact binary scaling isolates normalization from input rounding.
            # Decimal scaling near probability 1 changes a last bit which the
            # ill-conditioned inverse CDF can legitimately amplify.
            y[:, 10:] = np.ldexp(y[:, 10:], 3)
            return y

        other = fit_family(
            rescaled,
            q,
            entropy=[8141],
            plan=p,
            settings=settings,
            contrasts=3,
            blocks=2,
            arm="full_family",
        )
        np.testing.assert_array_equal(
            other.record()["family_basis"]["pool_directions"],
            pool["pool_directions"],
        )
        for mutate in ("mapping", "selections", "centers"):
            wrong = deepcopy(record)
            if mutate == "mapping":
                wrong["family_basis"][mutate][1]["mass"] = 0
            elif mutate == "selections":
                wrong["family_basis"][mutate][0]["indices"] = []
            else:
                wrong["family_basis"][mutate][0][0] += 0.01
            wrong["family_basis_sha256"] = sha256(json_bytes(wrong["family_basis"]))
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                restore_family(
                    wrong,
                    q,
                    entropy=[8141],
                    plan=p,
                    settings=settings,
                    contrasts=3,
                    blocks=2,
                    width=20,
                )

    def test_scaled_ridge_matches_independent_augmented_least_squares(self):
        q = AnalyticProposal()
        p, settings = policies()
        p["training_nodes"] = 256
        fitted = fit_family(
            integrand,
            q,
            entropy=[8143],
            plan=p,
            settings=settings,
            contrasts=3,
            blocks=2,
            arm="full_family",
        )
        points, weights = training_points(q, [8143], 256)
        logq = q.logpdf(points, "stabilized-mixture")
        h, y = fitted.basis.features(points, logq), integrand(points, logq)
        centered = h - weights @ h
        scales = np.sqrt(weights @ centered**2)
        scales = np.where(scales > 0, scales, 1)
        design = np.sqrt(weights)[:, None] * centered / scales
        penalty = p["relative_ridge"] * np.linalg.norm(design, 2) ** 2
        augmented = np.vstack([design, np.sqrt(penalty) * np.eye(design.shape[1])])
        rhs = np.vstack(
            [np.sqrt(weights)[:, None] * (y - weights @ y), np.zeros((design.shape[1], y.shape[1]))]
        )
        expected = np.linalg.lstsq(augmented, rhs, rcond=None)[0] / scales[:, None]
        np.testing.assert_allclose(fitted.coefficients, expected, atol=2e-8, rtol=2e-8)
        with self.assertRaises(ValueError):
            fit_coefficients(fitted.basis, points, weights, logq, y * np.nan, 1e-6)

    def test_decimal_mass_scaling_with_well_conditioned_probabilities(self):
        p, settings = policies()
        q = AnalyticProposal()
        p["training_nodes"] = 512

        def interior(x, logq, multiplier):
            y = integrand(x, logq)
            for start in (0, 10):
                # A separate synthetic conditional law, bounded away from the
                # inverse-probit singular endpoints; no production clipping.
                y[:, start + 4 : start + 10] = (
                    0.05 * y[:, start, None] + 0.9 * y[:, start + 4 : start + 10]
                )
            y[:, 10:] *= multiplier
            return y

        records = [
            fit_family(
                lambda x, q: interior(x, q, multiplier),
                q,
                entropy=[8146],
                plan=p,
                settings=settings,
                contrasts=3,
                blocks=2,
                arm="full_family",
            ).record()
            for multiplier in (1, 10)
        ]
        np.testing.assert_allclose(
            records[0]["family_basis"]["pool_directions"],
            records[1]["family_basis"]["pool_directions"],
            atol=2e-12,
            rtol=2e-12,
        )

    def test_missing_and_malformed_prior_blocks_fail_instead_of_zero_substitution(self):
        p, settings = policies()
        q = AnalyticProposal()
        p["training_nodes"] = 128
        for kind in ("missing", "negative_mass", "bad_probability", "zero_mass_nonzero_cdf"):

            def bad(x, logq):
                y = integrand(x, logq)
                if kind == "missing":
                    return y[:, :10]
                if kind == "negative_mass":
                    y[0, 10] = -1
                elif kind == "bad_probability":
                    y[0, 14] = 2 * y[0, 10]
                else:
                    y[0, 10] = 0
                    y[0, 14] = 1
                return y

            with self.subTest(kind=kind), self.assertRaises(ValueError):
                fit_family(
                    bad,
                    q,
                    entropy=[8144],
                    plan=p,
                    settings=settings,
                    contrasts=3,
                    blocks=2,
                    arm="full_family",
                )
