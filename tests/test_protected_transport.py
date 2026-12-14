"""Independent mixture identities, actual cache reuse and complete evidence tests."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.integrate import quad_vec
from scipy.stats import multivariate_normal, multivariate_t, norm, t

from nfl_value.control_variates import GaussianControls, METHOD
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from nfl_value.protective_mixture import restore_protective_mixture
from nfl_value.replicated_reference import SamplingProposal
from scripts import protected_transport as c, protected_transport_study as study
from scripts import triangular_transport as transport
from scripts.family_controls import restore_family
import test_triangular_transport as previous_tests


class NormalProposal(SamplingProposal):
    def components(self, method):
        return [(1.0, self.mean, self.covariance, None)]


def example():
    physical = NormalProposal(np.array([-1.0]), np.array([[0.8]]), np.zeros(1), np.eye(1), {})
    latent = c.latent_proposal(1, 0.9, 5)
    mapping = transport.TriangularMap([0], [0.7], [3], [[0.2]], [0.5])
    return c.ProtectedTransport(physical, latent, mapping, 0.3)


class ProtectedTransportMathTests(unittest.TestCase):
    def test_nonlinear_permuted_density_matches_independent_formula(self):
        physical = NormalProposal(
            np.array([0.2, -0.3]), np.array([[1.1, 0.2], [0.2, 0.9]]), np.zeros(2), np.eye(2), {}
        )
        latent = c.latent_proposal(2, 0.9, 5)
        mapping = transport.TriangularMap(
            [1, 0], [0.5, -1], [1.3, 2], [[0.2], [0.1, 0.6, 0.8, 0]], [0.7, 0.4]
        )
        sampling = c.ProtectedTransport(physical, latent, mapping, 0.5)
        x = np.array([[0.3, -0.7], [-5, 9], [4, -3], [0, 0]])
        u0, u1 = (x[:, 1] - 0.5) / 1.3, (x[:, 0] + 1) / 2
        z = np.column_stack([(u0 - 0.2) / 0.7, (u1 - 0.1 - 0.6 * u0 - 0.8 * np.tanh(u0)) / 0.4])
        q0 = multivariate_normal.pdf(x, physical.mean, physical.covariance)
        qt = (
            0.9 * multivariate_normal.pdf(z, np.zeros(2), np.eye(2))
            + 0.1 * multivariate_t.pdf(z, np.zeros(2), np.eye(2), df=5)
        ) / (1.3 * 0.7 * 2 * 0.4)
        np.testing.assert_allclose(np.exp(sampling.logpdf(x)), 0.5 * (q0 + qt), rtol=2e-14)
        np.testing.assert_allclose(mapping.forward(z), x, atol=3e-15)

    def test_full_density_bridge_both_control_families_and_signed_answers(self):
        sampling = example()
        basis = c.CombinedControls(
            sampling, GaussianControls(sampling.physical), GaussianControls(sampling.latent)
        )

        def integrate(value):
            x = np.array([[value]])
            q = sampling.logpdf(x)
            z = (value - 1.3) / 1.5
            independently = (
                0.3 * norm.pdf(value, -1, np.sqrt(0.8))
                + 0.7 * (0.9 * norm.pdf(z) + 0.1 * t.pdf(z, 5)) / 1.5
            )
            self.assertAlmostEqual(float(np.exp(q[0])), independently, places=13)
            self.assertLessEqual(
                float(np.exp(sampling.physical.logpdf(x, METHOD) - q)[0]), 1 / 0.3 + 1e-13
            )
            h = basis.features(x, q)[0]
            raw = np.exp(norm.logpdf(value, 0.2, 0.9) - q[0]) * np.array(
                [1, -5 + value, value * value]
            )
            return independently * np.r_[1, h, raw]

        answer, error = quad_vec(integrate, -np.inf, np.inf, epsabs=2e-10, epsrel=2e-10)
        self.assertLess(error, 1e-8)
        np.testing.assert_allclose(
            answer, np.r_[1, np.zeros(basis.width), 1, -4.8, 0.85], atol=2e-10
        )
        with self.assertRaises(ValueError):
            basis.features([[0.4]], sampling.latent.logpdf([[0.4]], METHOD))

    def test_bridge_preserves_a_constant_integral_from_either_representation(self):
        sampling = example()
        basis = c.CombinedControls(
            sampling, GaussianControls(sampling.physical), GaussianControls(sampling.latent)
        )
        x = np.linspace(-7, 9, 101)[:, None]
        q = sampling.logpdf(x)
        bridge = basis.features(x, q)[:, 0]
        r0 = np.exp(sampling.physical.logpdf(x, METHOD) - q)
        rt = np.exp(
            sampling.latent.logpdf(sampling.mapping.inverse(x), METHOD)
            - sampling.mapping.log_jacobian
            - q
        )
        np.testing.assert_allclose(-5 * r0 - (-5) * bridge, -5, atol=1e-14)
        np.testing.assert_allclose(
            -5 * rt - (-5) * (-sampling.mass / (1 - sampling.mass)) * bridge, -5, atol=1e-14
        )
        self.assertGreater(np.ptp(-5 * r0), 1)

    def test_nonlinear_sampling_replay_invalid_support_and_component_counts(self):
        sampling = example()
        x = sampling.points([20261213, 991], [16, 32, 64])
        np.testing.assert_array_equal(x, sampling.points([20261213, 991], [16, 32, 64]))
        self.assertEqual(x.shape, (112, 1))
        np.testing.assert_allclose(sampling.masses, [0.3, 0.63, 0.07])
        with self.assertRaises(ValueError):
            sampling.points([1], [16, 32])
        with self.assertRaises(ValueError):
            sampling.points([1], [16, 32, 17])
        for mass in (0, 1, np.nan):
            with self.assertRaises(ValueError):
                c.ProtectedTransport(sampling.physical, sampling.latent, sampling.mapping, mass)


class ProtectedTransportEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.parent, cls.fixture = previous_tests.TriangularTransportTests().small()
        cls.parent = {**cls.parent, "nodes_per_replicate": 512}
        cls.plan = {
            **json.loads(Path(study.CONFIG).read_bytes()),
            "diagnostic_nodes_per_component": 32,
        }
        cls.row, _ = study.trial(cls.fixture, cls.plan, cls.parent, 18, 73118)
        if cls.row["status"] != "complete":
            raise AssertionError(cls.row.get("error"))

    def restored(self):
        row, plan = self.row, self.plan
        _, initial, truths, _, _ = self.fixture
        n, blocks = len(truths[0]["mean"]), len(truths)
        p = study.execution_plan(plan, self.parent, n)
        entropy = row["fitting_entropy"]
        physical = restore_protective_mixture(row["physical_geometry"], initial, p)
        mapping = transport.TriangularMap(**row["map"]["state"])
        latent = c.latent_proposal(
            len(initial.mean), plan["latent_central_mass"], plan["latent_df"]
        )
        base = restore_family(
            row["arms"]["baseline"]["fit"],
            physical,
            entropy=[*entropy, 92],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            width=blocks * (1 + 4 * n),
        )
        other = restore_family(
            row["latent_fit"],
            latent,
            entropy=[*entropy, 94],
            plan=p,
            settings=plan,
            contrasts=n,
            blocks=blocks,
            width=blocks * (1 + 4 * n),
        )
        mixture = c.ProtectedTransport(physical, latent, mapping, plan["physical_mass"])
        return p, mixture, base, other

    def test_reuse_preserves_full_cost_and_actual_training_responses(self):
        row, plan = self.row, self.plan
        study.validate(row, self.fixture, plan, self.parent, 18, 73118)
        p, sampling, base, other = self.restored()
        stages = row["work_stages"]
        self.assertEqual(stages["map_reuse"], 0)
        self.assertEqual(stages["joint_fit"], 0)
        self.assertEqual(
            row["map_reuse"]["previously_charged_density_calls"], p["em_rounds"] * p["em_nodes"]
        )
        self.assertEqual(sum(stages.values()), row["work"]["total"])
        expected = (
            stages["physical_geometry"]
            + 2 * p["training_nodes"]
            + p["allocation_replicates"] * p["allocation_component_nodes"] * len(sampling.parts)
            + p["replicates"] * (p["nodes_per_replicate"] + 2 * p["correction_nodes_per_replicate"])
        )
        self.assertEqual(row["prospective_standalone_target_calls"], expected)
        _, _, _, y = c.cached_batch(row["physical_cache"], base, sampling.physical, p)
        self.assertEqual(y.shape[1], 99)
        x, _, q, _ = c.cached_batch(row["physical_cache"], base, sampling.physical, p)
        expected_y = (
            self.fixture[-1](x, q)
            * (1 + p["known_surrogate_amplitude"] * np.sin(x.sum(axis=1)))[:, None]
        )
        np.testing.assert_array_equal(y, expected_y)

    def test_joint_fit_matches_independent_augmented_regression(self):
        p, s, base, other = self.restored()
        row = self.row
        x0, w0, q0, y0 = c.cached_batch(row["physical_cache"], base, s.physical, p)
        zl, wl, ql, yl = c.cached_batch(row["latent_cache"], other, s.latent, p)
        x = np.vstack([x0, s.mapping.forward(zl)])
        w = np.r_[s.mass * w0, (1 - s.mass) * wl]
        q = s.logpdf(x)
        y = np.vstack([y0, yl]) * np.exp(np.r_[q0, ql - s.mapping.log_jacobian] - q)[:, None]
        h = c.CombinedControls(s, base.basis, other.basis).features(x, q)
        hc, yc = h - w @ h, y - w @ y
        scale = np.sqrt(w @ (hc * hc))
        scale = np.where(scale > 0, scale, 1)
        a = np.sqrt(w)[:, None] * hc / scale
        penalty = p["relative_ridge"] * np.linalg.norm(a, 2) ** 2
        expected = (
            np.linalg.lstsq(
                np.vstack([a, np.sqrt(penalty) * np.eye(a.shape[1])]),
                np.vstack([np.sqrt(w)[:, None] * yc, np.zeros((a.shape[1], y.shape[1]))]),
                rcond=None,
            )[0]
            / scale[:, None]
        )
        np.testing.assert_allclose(
            row["arms"]["candidate"]["fit"]["coefficients"], expected, rtol=2e-7, atol=2e-8
        )

    def test_corrupt_reused_evidence_density_diagnostics_and_cost_are_rejected(self):
        for field in ("em_density", "reuse", "cache", "joint", "work", "diagnostic", "reference"):
            bad = deepcopy(self.row)
            if field == "em_density":
                bad["physical_geometry"]["tail_geometry"]["stages"][0]["log_density"][0] += 0.01
            elif field == "reuse":
                bad["map_reuse"]["new_target_calls"] = 1
            elif field == "cache":
                bad["physical_cache"]["responses"][0][0] += 0.01
            elif field == "joint":
                bad["arms"]["candidate"]["fit"]["coefficients"][0][0] += 0.01
            elif field == "work":
                bad["prospective_standalone_target_calls"] -= 1
            elif field == "diagnostic":
                bad["arms"]["candidate"]["diagnostic"]["terms"][0]["residual"][0] += 0.01
            else:
                bad["training_reference"][0] += 0.01
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.validate(bad, self.fixture, self.plan, self.parent, 18, 73118)
        p, s, base, _ = self.restored()
        wrong = deepcopy(self.row["physical_cache"])
        wrong["entropy"][-1] = 97
        with self.assertRaises(ValueError):
            c.cached_batch(wrong, base, s.physical, p)

    def test_exact_trial_replay_and_failed_map_are_retained(self):
        again, _ = study.trial(self.fixture, self.plan, self.parent, 18, 73118)
        self.assertEqual(json_bytes(again), json_bytes(self.row))
        with patch.object(c, "reused_map_samples", side_effect=ValueError("forced reuse failure")):
            failed, _ = study.trial(self.fixture, self.plan, self.parent, 18, 73118)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["failed_stage"], "map_reuse")
        study.validate(failed, self.fixture, self.plan, self.parent, 18, 73118)

    def test_frozen_plan_missing_denominators_and_saved_stops_cannot_pass(self):
        plan = json.loads(Path(study.CONFIG).read_bytes())
        study.require_plan(plan)
        with self.assertRaises(ValueError):
            study.require_plan({**plan, "physical_mass": 0.8})
        small = {**plan, "targets": [20], "trials": 2, "maximum_stored_bytes": 10000}
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(study, "fixtures", return_value=(None, {20: None})),
            patch.object(study, "trial", side_effect=AssertionError("do not top up")),
        ):
            output = EvidenceStore(directory)
            digest, m, _ = study.build(output, small, "b" * 40, progress=lambda _: None)
            _, rows = study.read_result(output, digest)
            self.assertEqual(m["decision"], "reject")
            self.assertEqual(m["summaries"]["20"]["unattempted"], 2)
            with self.assertRaises(ValueError):
                study.summarize({"20": [rows["20"][0]] * 2}, small)
            replay, _, _ = study.build(
                EvidenceStore(directory, compare=True),
                small,
                "b" * 40,
                stops={f"20/{r['trial']}": r["error"] for r in rows["20"]},
                progress=lambda _: None,
            )
            self.assertEqual(replay, digest)
            forged = output.put(json_bytes({**m, "ranking_ready": True}), manifest=True)
            with self.assertRaises(ValueError):
                study.read_result(output, forged)


if __name__ == "__main__":
    unittest.main()
