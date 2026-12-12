"""Independent change-of-variables answers and frozen evidence contracts."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from numpy.polynomial.hermite_e import hermegauss
from scipy.stats import norm

from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from scripts import triangular_transport as transport, transport_study as study
from scripts.family_targets import fixture as family_fixture
from test_confirmation_study import fixture as small_policy


def example():
    return transport.TriangularMap([0, 1], [0, 0], [2, 3], [[0], [0, 0.6, 0.8, 0]], [0.5, 0.8])


class TriangularTransportTests(unittest.TestCase):
    def test_inverse_permutation_extreme_points_and_independent_jacobian(self):
        mapping = transport.TriangularMap(
            [1, 0], [1, -2], [2, 3], [[0.2], [0.1, -0.6, 0.8, 0.4]], [0.5, 0.8]
        )
        z = np.array([[0.2, -0.7], [-40, 30], [30, -40]])
        np.testing.assert_allclose(mapping.inverse(mapping.forward(z)), z, rtol=1e-12, atol=1e-12)
        x = np.array([[3, -4], [100, -100]])
        np.testing.assert_allclose(mapping.forward(mapping.inverse(x)), x, rtol=1e-12, atol=1e-12)
        step = 1e-5
        jac = np.column_stack(
            [
                (
                    mapping.forward(z[:1] + np.eye(2)[j] * step)
                    - mapping.forward(z[:1] - np.eye(2)[j] * step)
                )[0]
                / (2 * step)
                for j in range(2)
            ]
        )
        self.assertAlmostEqual(abs(np.linalg.det(jac)), 2.4, places=9)
        self.assertAlmostEqual(mapping.log_jacobian, np.log(2.4), places=14)

    def test_independent_density_and_signed_integral_need_nonunit_jacobian(self):
        mapping = example()

        def density(x):
            mean = 0.9 * x[:, 0] + 2.4 * np.tanh(x[:, 0] / 2)
            return norm.logpdf(x[:, 0]) + norm.logpdf(x[:, 1], loc=mean, scale=2.4)

        def function(x, logq):
            mass = np.exp(density(x) - logq)
            return mass[:, None] * np.column_stack([np.ones(len(x)), -5 + x[:, 0] + x[:, 1]])

        v, w = hermegauss(32)
        z = np.array(np.meshgrid(v, v)).reshape(2, -1).T
        weights = np.outer(w, w).ravel() / (2 * np.pi)
        q = norm.logpdf(z).sum(axis=1)
        np.testing.assert_allclose(
            transport.pullback_density(density, mapping)(z), q, rtol=2e-14, atol=2e-13
        )
        y = transport.pullback_integrand(function, mapping)(z, q)
        np.testing.assert_allclose(weights @ y, [1, -5], atol=1e-13)
        wrong = weights @ function(mapping.forward(z), q)
        self.assertAlmostEqual(wrong[0], 1 / 2.4, places=12)

    def test_weighted_fit_matches_independent_augmented_regression(self):
        rng = np.random.default_rng(2026121217)
        x = rng.normal(size=(160, 3))
        x[:, 2] += 0.7 * np.tanh(x[:, 0]) + 0.3 * x[:, 1]
        logw = -0.2 * x[:, 0] ** 2
        mapping, record = transport.fit(
            x, logw, order=[0, 1, 2], ridge=1e-6, entropy=[20261212, 91]
        )
        w = np.exp(logw - np.log(np.exp(logw).sum()))
        u = (x - mapping.mean) / mapping.scale
        for j in (1, 2):
            h = transport.features(u[:, :j])[:, 1:]
            mean = w @ h
            yc = u[:, j] - w @ u[:, j]
            scales = np.sqrt(w @ ((h - mean) ** 2))
            scales = np.where(scales > 0, scales, 1)
            a = np.sqrt(w)[:, None] * (h - mean) / scales
            penalty = 1e-6 * np.linalg.norm(a, 2) ** 2
            beta = (
                np.linalg.lstsq(
                    np.vstack([a, np.sqrt(penalty) * np.eye(a.shape[1])]),
                    np.r_[np.sqrt(w) * yc, np.zeros(a.shape[1])],
                    rcond=None,
                )[0]
                / scales
            )
            expected = np.r_[w @ u[:, j] - mean @ beta, beta]
            np.testing.assert_allclose(mapping.coefficients[j], expected, rtol=1e-10, atol=1e-11)
        self.assertGreater(record["effective_sample_size"], 100)
        np.testing.assert_allclose(transport.normalized_weights(logw + 1000), w, rtol=2e-13)
        restored = transport.restore(
            record, order=[0, 1, 2], ridge=1e-6, entropy=[20261212, 91], nodes=160
        )
        np.testing.assert_array_equal(restored.forward(x), mapping.forward(x))
        bad = deepcopy(record)
        bad["state"]["coefficients"][1][0] += 0.01
        with self.assertRaises(ValueError):
            transport.restore(bad, order=[0, 1, 2], ridge=1e-6, entropy=[20261212, 91], nodes=160)

    def test_invalid_weights_scales_order_and_empty_samples_fail(self):
        for w in ([np.nan, 1], [np.inf, 1], [-np.inf, -np.inf], []):
            with self.subTest(w=w), self.assertRaises(ValueError):
                transport.normalized_weights(w)
        for change in (
            {"residual_scale": [0, 1]},
            {"scale": [1, -1]},
            {"order": [1, 1]},
            {"coefficients": [[0], [0, 1]]},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                transport.TriangularMap(**{**example().state(), **change})
        for x in (np.ones((4, 2)), np.empty((0, 2))):
            with self.assertRaises(ValueError):
                transport.fit(x, np.zeros(len(x)), order=[0, 1], ridge=1e-6, entropy=[19])
        with self.assertRaises(ValueError):
            example().forward([[np.nan, 1]])

    def small(self):
        plan = json.loads(Path(study.CONFIG).read_bytes())
        kernel = study.require_plan(plan)
        _, (_, (_, family, full)) = study.parent_study.require_plan(kernel)
        parent, _ = small_policy()
        parent.update(nodes_per_replicate=256, allocation_minimum_nodes=32)
        return (
            {**plan, "map_training_nodes": 128, "diagnostic_nodes_per_component": 32},
            parent,
            family_fixture(18, family, full),
        )

    def test_complete_trial_work_domains_corruption_and_exact_replay(self):
        plan, parent, fixture = self.small()
        row, _ = study.trial(fixture, plan, parent, 18, 71918)
        self.assertEqual(row["status"], "complete", row.get("error"))
        study.validate(row, fixture, plan, parent, 18, 71918)
        self.assertEqual(sum(row["work_stages"].values()), row["work"]["total"])
        self.assertLess(
            row["prospective_standalone_target_calls"], row["work"]["total"] + 64 * (256 + 64)
        )
        for field in (
            "map",
            "work_stages",
            "prospective_standalone_target_calls",
            "diagnostic",
            "allocation",
        ):
            bad = deepcopy(row)
            if field == "map":
                bad[field]["state"]["mean"][0] += 0.1
            elif field == "work_stages":
                bad[field]["map_fit"] -= 1
            elif field == "diagnostic":
                bad["arms"]["candidate"][field]["entropy"][-1] = 81
            elif field == "allocation":
                bad["arms"]["candidate"][field]["counts"][0] *= 2
            else:
                bad[field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.validate(bad, fixture, plan, parent, 18, 71918)
        again, _ = study.trial(fixture, plan, parent, 18, 71918)
        self.assertEqual(json_bytes(again), json_bytes(row))
        with patch(
            "scripts.transport_study.transport.fit", side_effect=ValueError("forced map failure")
        ):
            failure, _ = study.trial(fixture, plan, parent, 18, 71918)
        self.assertEqual(failure["status"], "failed")
        self.assertEqual(failure["failed_stage"], "map_fit")
        study.validate(failure, fixture, plan, parent, 18, 71918)

    def test_diagnosis_keeps_signed_components_and_incomplete_denominators(self):
        from scripts.analyze_transport import diagnose

        z = np.arange(-3.5, 4.5)[:, None] * np.ones((1, 99))
        terms = [study.variance_terms(z, 2 * z), study.variance_terms(3 * z, -z)]
        baseline = dict(
            mixture_masses=[0.25, 0.75], allocation={"counts": [8, 32]}, diagnostic={"terms": terms}
        )
        candidate = {**baseline, "allocation": {"counts": [16, 16]}}
        row = dict(
            status="complete",
            trial=0,
            arms=dict(baseline=baseline, candidate=candidate),
            map=dict(
                effective_sample_size=80,
                maximum_weight=0.02,
                state={"residual_scale": [1, 0.5, 1, 0.4]},
            ),
            round_trip_maximum_absolute_error=1e-12,
        )
        result = diagnose([row])
        expected = (0.25**2 / 16 + 16 * 0.75**2 / 16) / (0.25**2 / 8 + 16 * 0.75**2 / 32)
        self.assertEqual(result["coordinates_worsened"], 99)
        for group in result["prior_functional_groups"].values():
            self.assertAlmostEqual(group["candidate_vs_baseline"], expected)
        signed = [r["signed_terms"]["minus_twice_covariance"] for r in result["component_records"]]
        self.assertTrue(any(v < 0 for v in signed) and any(v > 0 for v in signed))
        self.assertFalse(
            diagnose([row, {"status": "unattempted", "error": "storage limit"}])[
                "complete_denominator_analysis_available"
            ]
        )

    def test_stops_frozen_design_and_forged_manifest_cannot_pass(self):
        plan = json.loads(Path(study.CONFIG).read_bytes())
        with self.assertRaises(ValueError):
            study.require_plan({**plan, "order": [0, 1, 2, 3]})
        small = {**plan, "targets": [20], "trials": 2, "maximum_stored_bytes": 10000}
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(study, "fixtures", return_value=(None, {20: None})),
            patch.object(study, "trial", side_effect=AssertionError("must not retry saved stops")),
        ):
            output = EvidenceStore(directory)
            digest, manifest, _ = study.build(output, small, "b" * 40, progress=lambda _: None)
            _, rows = study.read_result(output, digest)
            self.assertEqual(manifest["decision"], "reject")
            self.assertEqual(manifest["summaries"]["20"]["unattempted"], 2)
            with self.assertRaises(ValueError):
                study.summarize({"20": [rows["20"][0]] * 2}, small)
            stops = {f"20/{r['trial']}": r["error"] for r in rows["20"]}
            replay, _, _ = study.build(
                EvidenceStore(directory, compare=True),
                small,
                "b" * 40,
                stops=stops,
                progress=lambda _: None,
            )
            self.assertEqual(replay, digest)
            for field, value in [
                ("source_sha256", "0" * 64),
                ("experiment", "wrong"),
                ("objects", {}),
                ("ranking_ready", True),
                ("decision", "pass"),
            ]:
                bad = output.put(json_bytes({**manifest, field: value}), manifest=True)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    study.read_result(output, bad)


if __name__ == "__main__":
    unittest.main()
