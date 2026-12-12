"""Independent kernel integrals, four-way interactions and retained evidence."""

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.integrate import quad
from scipy.special import ndtri

from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from scripts import kernel_controls as controls, kernel_study as study
from scripts.amortized_controls import QuantileControls
from scripts.family_targets import fixture as family_fixture
from test_confirmation_study import fixture as small_policy


class KernelControlsTests(unittest.TestCase):
    def test_independent_scalar_integrals_and_tensor_zero_expectation(self):
        centers = np.array([[0, 0.1, 1], [0.7, 0.2, 0.3], [1, 1, 1]])
        basis = controls.ProductKernels(
            (1.0, np.zeros(3), np.eye(3), None), [0, 1, 2], centers, 0.25
        )
        answers = []
        for center in centers:
            answers.append(
                np.prod(
                    [
                        quad(lambda u: np.exp(-8 * (u - c) ** 2), 0, 1, epsabs=1e-13)[0]
                        for c in center
                    ]
                )
            )
        np.testing.assert_allclose(basis.expectation, answers, rtol=2e-14)
        nodes, weights = leggauss(20)
        indices = np.array(list(product(range(20), repeat=3)))
        cube = (nodes[indices] + 1) / 2
        weights = np.prod(weights[indices] / 2, axis=1)
        features = basis.features(ndtri(cube), np.zeros(len(cube)))
        np.testing.assert_allclose(weights @ features, 0, atol=3e-15)
        f = -7 + features @ np.array([2.0, -4.0, 0.7])
        self.assertAlmostEqual(float(weights @ f), -7, places=12)

    def test_four_way_interaction_is_not_a_pairwise_basis(self):
        part = (1.0, np.zeros(4), np.eye(4), None)
        center = np.array([[0.2, 0.3, 0.4, 0.25]])
        choices = np.array(list(product((0, 1), repeat=4)))
        cube = np.where(choices, 0.8, 0.1)
        signs = (-1.0) ** np.sum(1 - choices, axis=1)
        kernel = controls.ProductKernels(part, [0, 1, 2, 3], center, 0.25)
        expected = np.prod(
            np.exp(-8 * (0.8 - center[0]) ** 2) - np.exp(-8 * (0.1 - center[0]) ** 2)
        )
        observed = float((signs @ kernel.unit_features(cube))[0])
        self.assertGreater(abs(expected), 0.01)
        self.assertAlmostEqual(observed, float(expected), places=14)
        pairwise = QuantileControls(part, [0, 1, 2, 3], [0.25, 0.5, 0.75])
        np.testing.assert_allclose(signs @ pairwise.unit_features(cube), 0, atol=1e-15)

    def fitted_example(self):
        part = (1.0, np.array([0.3, -0.4]), np.array([[1, 0.2], [0.2, 1.5]]), 5)
        x = np.random.default_rng(191821).normal(size=(128, 2))
        q = np.zeros(128)
        y = np.column_stack([-3 + x[:, 0] ** 2 - x[:, 1], -2 * x[:, 0] * x[:, 1]])
        options = dict(
            order=[1, 0],
            center_count=8,
            bandwidth=0.25,
            center_entropy=[191821, 72],
            entropy=[191821, 70],
            ridge=1e-6,
        )
        basis, coefficient, record = controls.fit(part, x, q, y, **options)
        return part, x, q, y, options, basis, coefficient, record

    def test_regression_matches_independent_augmented_least_squares(self):
        _, x, q, y, _, basis, coef, _ = self.fitted_example()
        h = basis.features(x, q)
        h -= h.mean(axis=0)
        scales = np.sqrt(np.mean(h * h, axis=0))
        a = h / scales / np.sqrt(len(h))
        b = (y - y.mean(axis=0)) / np.sqrt(len(y))
        penalty = 1e-6 * np.linalg.norm(a, 2) ** 2
        expected = (
            np.linalg.lstsq(
                np.vstack([a, np.sqrt(penalty) * np.eye(a.shape[1])]),
                np.vstack([b, np.zeros((a.shape[1], y.shape[1]))]),
                rcond=None,
            )[0]
            / scales[:, None]
        )
        np.testing.assert_allclose(coef, expected, rtol=2e-10, atol=2e-10)

    def test_saved_centers_coefficients_component_and_entropy_are_bound(self):
        part, _, _, _, options, _, coef, record = self.fitted_example()
        args = dict(**options, nodes=128, width=2)
        _, actual = controls.restore(record, part, **args)
        np.testing.assert_array_equal(actual, coef)
        for key in (
            "centers",
            "coefficients",
            "expectations_sha256",
            "center_entropy",
            "training_entropy",
        ):
            bad = deepcopy(record)
            if key in ("centers", "coefficients"):
                bad[key][0][0] += 0.001
            elif key.endswith("entropy"):
                bad[key][-1] += 1
            else:
                bad[key] = "0" * 64
            with self.subTest(key=key), self.assertRaises(ValueError):
                controls.restore(bad, part, **args)
        with self.assertRaises(ValueError):
            controls.restore(record, (*part[:3], 6), **args)
        with self.assertRaises(ValueError):
            controls.restore(record, part, **{**args, "center_entropy": args["entropy"]})

    def test_invalid_basis_and_seed_inputs_fail_explicitly(self):
        part = (1.0, np.zeros(2), np.eye(2), None)
        for center in ([[0.5]], [[-0.1, 0.2]], [[np.nan, 0.2]], []):
            with self.subTest(center=center), self.assertRaises(ValueError):
                controls.ProductKernels(part, [0, 1], center, 0.25)
        for count in (0, 3, True):
            with self.assertRaises(ValueError):
                controls.centers([81], 2, count)
        with self.assertRaises(ValueError):
            controls.centers([], 2, 8)
        basis = controls.ProductKernels(part, [0, 1], [[0.5, 0.5]], 0.25)
        with self.assertRaises(ValueError):
            basis.features([[0, 1]], [np.nan])
        with self.assertRaises(ValueError):
            basis.unit_features([[0.5, 1.01]])

    def test_trial_separation_work_corruption_and_exact_reconstruction(self):
        plan = json.loads(Path(study.CONFIG).read_bytes())
        parent_plan, (_, (_, family, full)) = study.require_plan(plan)
        self.assertNotEqual(plan["base_seed"], parent_plan["base_seed"])
        with self.assertRaises(ValueError):
            study.require_plan({**plan, "bandwidth": 0.5})
        parent, _ = small_policy()
        parent.update(nodes_per_replicate=256, allocation_minimum_nodes=32)
        fixture = family_fixture(18, family, full)
        small = {
            **plan,
            "center_count": 8,
            "training_nodes_per_component": 32,
            "diagnostic_nodes_per_component": 32,
        }
        row, timing = study.trial(fixture, small, parent, 18, 90182)
        self.assertEqual(row["status"], "complete", row.get("error"))
        self.assertGreater(timing["kernel_fit_and_capacity_seconds"], 0)
        study.validate(row, fixture, small, parent, 18, 90182)
        for field in (
            "diagnostic_hashes",
            "component_fits",
            "prospective_standalone_target_calls",
            "diagnostic_terms",
        ):
            bad = deepcopy(row)
            if field == "diagnostic_hashes":
                bad[field][0]["entropy"] = bad["component_fits"][0]["training_entropy"]
            elif field == "component_fits":
                bad[field][0]["center_entropy"][-1] += 1
            elif field == "diagnostic_terms":
                bad[field][0]["minus_twice_covariance"][0] += 1
            else:
                bad[field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.validate(bad, fixture, small, parent, 18, 90182)
        repeated, _ = study.trial(fixture, small, parent, 18, 90182)
        self.assertEqual(json_bytes(row), json_bytes(repeated))
        with patch(
            "scripts.kernel_study.controls.fit", side_effect=ValueError("forced fit failure")
        ):
            failed, _ = study.trial(fixture, small, parent, 18, 90182)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["failed_stage"], "kernel_fit")
        study.validate(failed, fixture, small, parent, 18, 90182)
        with tempfile.TemporaryDirectory() as directory:
            store = EvidenceStore(directory)
            body, logical, size = study.previous.encode(row)
            entry = dict(sha256=store.put(body), logical_sha256=logical, logical_bytes=size)
            self.assertEqual(study.previous.decode(store, entry), row)
            with self.assertRaises(ValueError):
                study.previous.decode(store, {**entry, "logical_sha256": "0" * 64})

    def test_unattempted_and_duplicate_denominators_cannot_pass(self):
        plan = {**json.loads(Path(study.CONFIG).read_bytes()), "targets": [20], "trials": 1}
        row = {**study.identity(plan, 20, 0), "status": "unattempted", "error": "storage limit"}
        study.validate(row, None, plan, None, 20, 0)
        summary = study.summarize({"20": [row]}, plan)["20"]
        self.assertEqual(summary["unattempted"], 1)
        self.assertFalse(summary["feasibility_passed"])
        with self.assertRaises(ValueError):
            study.summarize({"20": [row, row]}, plan)
        with self.assertRaises(ValueError):
            study.validate({**row, "work": {"total": 1}}, None, plan, None, 20, 0)

    def test_manifest_replay_retains_stops_and_rejects_forged_identity(self):
        plan = {
            **json.loads(Path(study.CONFIG).read_bytes()),
            "targets": [20],
            "trials": 2,
            "maximum_stored_bytes": 10000,
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(study, "fixtures", return_value=(None, {20: None})),
            patch.object(study, "trial", side_effect=AssertionError("must retain stop")),
        ):
            output = EvidenceStore(directory)
            digest, original, _ = study.build(output, plan, "a" * 40, progress=lambda _: None)
            manifest, rows = study.read_result(output, digest)
            self.assertEqual(manifest, original)
            self.assertEqual(manifest["summaries"]["20"]["unattempted"], 2)
            self.assertEqual(manifest["decision"], "reject")
            stops = {f"20/{r['trial']}": r["error"] for r in rows["20"]}
            replay, _, _ = study.build(
                EvidenceStore(directory, compare=True),
                plan,
                "a" * 40,
                stops=stops,
                progress=lambda _: None,
            )
            self.assertEqual(replay, digest)
            for field, value in (
                ("experiment", "wrong-study"),
                ("source_sha256", "0" * 64),
                ("numerical_certified", True),
                ("objects", {}),
                ("decision", "pass"),
            ):
                bad = {**manifest, field: value}
                bad_digest = output.put(json_bytes(bad), manifest=True)
                with self.subTest(field=field), self.assertRaises(ValueError):
                    study.read_result(output, bad_digest)

    def test_component_diagnosis_reconciles_signed_energy_and_retains_denominators(self):
        from scripts.analyze_kernel_controls import component_evidence, scalar_rescaling_diagnostic

        z = np.arange(-3.5, 4.5)[:, None]
        terms = [controls.variance_terms(z, 2 * z), controls.variance_terms(3 * z, -z)]
        row = dict(
            trial=0,
            status="complete",
            mixture_masses=[0.25, 0.75],
            allocation={"counts": [8, 32]},
            training_terms=terms,
            diagnostic_terms=terms,
            training_floor=[{"projection_residual_energy": [0.0]}] * 2,
            component_fits=[{"component_sha256": "a" * 64}, {"component_sha256": "b" * 64}],
        )
        result = component_evidence([row])
        slots = result["component_slots"]
        self.assertAlmostEqual(sum(s["residual_share"] for s in slots.values()), 1)
        expected = float(np.var(z) * (0.25**2 / 8 + 16 * 0.75**2 / 32))
        self.assertAlmostEqual(sum(s["diagnostic"]["residual"] for s in slots.values()), expected)
        self.assertLess(slots["0"]["diagnostic"]["minus_twice_covariance"], 0)
        self.assertGreater(slots["1"]["diagnostic"]["minus_twice_covariance"], 0)
        scalar = scalar_rescaling_diagnostic(slots["0"]["diagnostic"])
        self.assertAlmostEqual(scalar["hindsight_scalar"], 0.5)
        self.assertAlmostEqual(scalar["minimum_empirical_ratio"], 0)
        self.assertFalse(scalar["estimator_selected"])
        self.assertLess(
            scalar_rescaling_diagnostic(slots["1"]["diagnostic"])["hindsight_scalar"], 0
        )
        self.assertFalse(
            component_evidence([row, {"status": "unattempted"}])[
                "complete_denominator_analysis_available"
            ]
        )
        bad = deepcopy(row)
        bad["diagnostic_terms"][0]["minus_twice_covariance"][0] = 0
        with self.assertRaises(ValueError):
            component_evidence([bad])


if __name__ == "__main__":
    unittest.main()
