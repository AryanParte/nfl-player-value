"""Independent algebra, shared-work conservation and immutable lifecycle checks."""

from concurrent.futures import Future
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.integrate import quad_vec

from nfl_value.control_variates import training_points
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from scripts import capacity_study as study
from scripts.control_capacity import (
    capacity_diagnostic,
    fit_all,
    greedy_response,
    ratio_responses,
    remove_span,
    span,
    validate_fits,
    weighted_center,
)
from scripts.family_controls import select_columns
from scripts.family_study import assess, expected_family
from scripts.family_targets import FamilyTarget, fixture as family_fixture
from test_confirmation_study import fixture as small_policy
from test_endpoint_controls import AnalyticProposal
from test_family_controls import integrand


def plan():
    return json.loads(Path("config/control-capacity-v1.json").read_bytes())


class ExhaustedPool:
    def __init__(self, **_kwargs):
        self.p = plan()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        pass

    def submit(self, _worker, job):
        i, j, _ = job
        f = Future()
        f.set_result(
            (
                dict(
                    target=i,
                    trial=j,
                    truths=[{"mean": [0.0] * 8}] * 3,
                    masses=[1.0, 0.7, 1.4],
                    record=dict(
                        status="unattempted",
                        error="aggregate time limit",
                        **study.identity(self.p, i, j),
                    ),
                ),
                {},
            )
        )
        return f


class CapacityTests(unittest.TestCase):
    def test_full_pool_cannot_replace_failed_candidate_or_incomplete_evidence(self):
        p = plan()
        summaries = {
            f"{v}/{i}": dict(
                complete=32,
                screen_passed=True,
                mean_scaled_mse={"selected8": 1.0, "full_pool": 0.1, "response8": 0.8}[v],
            )
            for v in p["variants"]
            for i in p["targets"]
        }
        self.assertTrue(study.decide(summaries, p)["progress_to_further_validation"])
        summaries["response8/18"]["screen_passed"] = False
        decision = study.decide(summaries, p)
        self.assertTrue(decision["efficiency_passed"])
        self.assertFalse(decision["progress_to_further_validation"])
        summaries["response8/18"]["screen_passed"] = True
        summaries["response8/20"]["complete"] = 31
        decision = study.decide(summaries, p)
        self.assertFalse(decision["progress_to_further_validation"])
        self.assertIsNone(decision["new_case_combined_mse_ratio"])

    def test_diagnosis_uses_same_late_prior_coordinate_and_keeps_shared_failure(self):
        from scripts.analyze_control_capacity import analyze

        p = {**plan(), "targets": [20], "trials": 2}
        expected, den, _, _, upper = expected_family(8, [1, 0.7, 1.4])
        raw = np.tile(expected, (64, 1))
        for j, k in enumerate(den):
            if k >= 0:
                raw[:, j] *= raw[:, k]
        values = np.column_stack([raw, raw[:, upper] - 0.05])
        assessment = assess(values, 8, [1, 0.7, 1.4])
        mse = [1.0] * 72
        mse[71] = 3.0
        row = dict(
            status="complete",
            work={"total": 500},
            assessments={v: assessment for v in p["variants"]},
            coarse={v: values.tolist() for v in p["variants"]},
            correction=np.zeros_like(values).tolist(),
            diagnostics={
                v: {
                    key: list(range(72))
                    for key in (
                        "response_energy",
                        "projection_residual_energy",
                        "regularized_response_residual_energy",
                    )
                }
                for v in p["variants"]
            },
        )
        failed = dict(status="failed", failed_stage="shared_fits", work={"total": 100})
        manifest = dict(
            plan=p,
            decision={"progress_to_further_validation": False},
            objects={"20/0": "first", "20/1": "second"},
            summaries={f"{v}/20": {"mse_per_coordinate": mse} for v in p["variants"]},
        )
        from unittest.mock import Mock

        store = Mock()
        store.read.side_effect = lambda key: json_bytes(
            {"record": row if key == "first" else failed}
        )
        with patch("scripts.analyze_control_capacity.read_result", return_value=(manifest, {})):
            result = analyze(store, "synthetic")
        finding = result["findings"]["20"]
        self.assertEqual(finding["shared_construction_failures"], {"shared_fits": 1})
        self.assertEqual(finding["shared_work_range"], [100, 500])
        for variant in finding["variants"].values():
            cdf = variant["diagnostics"]["cdf"]
            self.assertEqual(cdf["coordinate"]["prior_block"], 2)
            self.assertEqual(cdf["coordinate"]["contrast"], 7)
            self.assertEqual(cdf["training_energy_means"]["projection_residual_energy"], 71)
        self.assertEqual(result["decision_unchanged"], manifest["decision"])

    def test_frozen_policy_preserves_scoring_and_numerical_contract(self):
        p = plan()
        family, parent = study.require_plan(p)
        self.assertEqual(p["marginal_undercoverage_alpha"], 0.01 / 300)
        self.assertEqual(parent["maximum_target_evaluations"], 160000)
        self.assertNotEqual(p["base_seed"], family["base_seed"])
        self.assertEqual(p["new_geometries"], [20, 21])
        for field, value in (
            ("trials", 64),
            ("candidate", "full_pool"),
            ("controls_per_component", 16),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.require_plan({**p, field: value})

    def test_response_alignment_beats_irrelevant_feature_scale(self):
        q, _ = np.linalg.qr(np.random.default_rng(441).normal(size=(80, 4)))
        h = np.column_stack([100 * q[:, 0], q[:, 1], q[:, 1], np.zeros(80)])
        r = np.column_stack([-3 * q[:, 1], 2 * q[:, 1]])
        self.assertEqual(greedy_response(h, r, 1, 1e-12)["indices"], [1])
        self.assertEqual(select_columns(h, np.ones(80) / 80, 1, 1e-12)["indices"], [0])
        self.assertEqual(greedy_response(h, np.zeros_like(r), 8, 1e-12)["indices"], [])
        bad = h.copy()
        bad[0, 0] = np.nan
        with self.assertRaises(ValueError):
            greedy_response(bad, r, 8, 1e-12)

    def test_polynomial_projection_matches_independent_least_squares(self):
        x = np.linspace(-1, 1, 81)
        w = np.ones(len(x)) / len(x)
        p = np.column_stack([x, x * x, x, np.ones(len(x))])
        y = np.column_stack([2 * x - 3 * x * x + x**3, -x + 2 * x**4])
        h, r = weighted_center(p, w), weighted_center(y, w)
        u, evidence = span(h)
        residual = remove_span(r, u)
        independent = r - h @ np.linalg.lstsq(h, r, rcond=max(h.shape) * np.finfo(float).eps)[0]
        self.assertEqual(evidence["rank"], 2)
        np.testing.assert_allclose(residual, independent, atol=2e-15)
        np.testing.assert_allclose(u.T @ residual, 0, atol=1e-15)
        self.assertTrue(np.array_equal(weighted_center(np.ones((81, 3)), w), np.zeros((81, 3))))

    def test_ratio_selection_is_own_mass_and_offset_invariant(self):
        rng = np.random.default_rng(882)
        y = rng.uniform(0.3, 2, (100, 14))
        w = np.ones(100) / 100
        base, masses = ratio_responses(y, w, 2, 2)
        changed = y.copy()
        changed[:, 7:] *= 7
        changed[:, 1:3] -= 3 * changed[:, 0, None]
        other, altered_masses = ratio_responses(changed, w, 2, 2)
        np.testing.assert_allclose(other, base, atol=1e-12)
        self.assertAlmostEqual(altered_masses[1], 7 * masses[1])
        changed[:, 7] = 0
        with self.assertRaisesRegex(ValueError, "training mass"):
            ratio_responses(changed, w, 2, 2)
        with self.assertRaises(ValueError):
            ratio_responses(y[:, :-1], w, 2, 2)

    def test_full_fit_evaluates_once_and_actual_selected_controls_integrate_to_zero(self):
        p = plan()
        _, parent = study.require_plan(p)
        parent = {**parent, "training_nodes": 256}
        q, records, diagnostics, calls = AnalyticProposal(), {}, {}, []

        def f(x, logq):
            calls.append(len(x))
            return integrand(x, logq)

        fits = fit_all(
            f,
            q,
            entropy=[4481],
            plan=parent,
            settings=p,
            contrasts=3,
            blocks=2,
            records=records,
            diagnostics=diagnostics,
        )
        self.assertEqual(calls, [256])
        for diagnostic in diagnostics.values():
            np.testing.assert_array_less(
                np.asarray(diagnostic["projection_residual_energy"]),
                np.asarray(diagnostic["regularized_response_residual_energy"]) + 1e-7,
            )
        validate_fits(
            records, q, entropy=[4481], plan=parent, settings=p, contrasts=3, blocks=2, width=20
        )
        x, w = training_points(q, [4481], 256)
        z, _ = ratio_responses(integrand(x, q.logpdf(x, "stabilized-mixture")), w, 3, 2)
        diagnostic = capacity_diagnostic(
            fits["response8"].basis, x, w, q.logpdf(x, "stabilized-mixture"), z
        )
        np.testing.assert_array_less(
            np.asarray(diagnostic["projection_residual_energy"]),
            np.asarray(diagnostic["response_energy"]) + 1e-10,
        )
        basis = fits["response8"].basis

        def integral(value):
            points = np.array([[value]])
            logq = q.logpdf(points, "stabilized-mixture")
            return basis.features(points, logq)[0] * np.exp(logq[0])

        result, error = quad_vec(integral, -np.inf, np.inf, epsabs=1e-10, epsrel=1e-10)
        self.assertLess(error, 1e-8)
        np.testing.assert_allclose(result, 0, atol=3e-10)
        for variant in ("full_pool", "response8"):
            wrong = deepcopy(records)
            wrong[variant]["coefficients"][0][0] += 1
            with self.assertRaises(ValueError):
                validate_fits(
                    wrong,
                    q,
                    entropy=[4481],
                    plan=parent,
                    settings=p,
                    contrasts=3,
                    blocks=2,
                    width=20,
                )

    def test_new_known_answers_match_reverse_convolution(self):
        p = plan()
        family, _ = study.require_plan(p)
        for i in p["new_geometries"]:
            target = FamilyTarget(p["new_targets"][str(i)], family["family"])
            truths = target.exact()
            for b, truth in enumerate(truths):
                means = (target.means + target.shifts[b] * target.direction) @ target.contrasts.T
                np.testing.assert_allclose(truth["mean"], target.probabilities @ means, atol=2e-15)
                for j in (0, 3, 7):
                    for key, probability in (("low", 0.025), ("high", 0.975)):
                        self.assertAlmostEqual(
                            target.cdf(truth[key][j], b, j, reverse=True), probability, places=9
                        )

    def test_small_paired_engine_conserves_components_work_and_randomization(self):
        p = plan()
        family, full = study.require_plan(p)
        parent, _ = small_policy()
        target, initial, truths, masses, f = family_fixture(16, family, full)
        record, _ = study.trial(target, initial, truths, masses, f, p, parent, 16, 9081)
        self.assertEqual(record["status"], "complete", record.get("error"))
        study.validate_record(record, initial, truths, masses, p, parent, 16, 9081)
        self.assertNotEqual(record["entropy"], record["fitting_entropy"])
        for field in ("coarse", "work", "fits", "components"):
            wrong = deepcopy(record)
            if field == "coarse":
                wrong[field]["response8"][0][0] += 0.1
            elif field == "work":
                wrong[field]["counts"]["fine_evaluation"] += 1
                wrong[field]["total"] += 1
            elif field == "fits":
                wrong[field]["response8"]["responses_sha256"] = "0" * 64
            else:
                wrong[field]["pilot_entropy"] = wrong["entropy"]
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.validate_record(wrong, initial, truths, masses, p, parent, 16, 9081)

    def test_shared_failure_retains_partial_fitting_records(self):
        p = plan()
        family, full = study.require_plan(p)
        parent, _ = small_policy()
        target, initial, truths, masses, f = family_fixture(16, family, full)
        with patch(
            "scripts.control_capacity.response_basis", side_effect=ValueError("forced fit failure")
        ):
            r, _ = study.trial(target, initial, truths, masses, f, p, parent, 16, 9082)
        self.assertEqual(r["status"], "failed")
        self.assertEqual(r["failed_stage"], "shared_fits")
        self.assertEqual(set(r["fits"]), {"selected8", "full_pool"})
        study.validate_record(r, initial, truths, masses, p, parent, 16, 9082)

    def test_real_manifest_lifecycle_and_readonly_exact_reconstruction(self):
        p = plan()
        with tempfile.TemporaryDirectory() as directory:
            store = EvidenceStore(Path(directory))
            with (
                patch("scripts.capacity_study.ProcessPoolExecutor", ExhaustedPool),
                patch(
                    "scripts.capacity_study.fixture",
                    return_value=(None, None, [{"mean": [0.0] * 8}] * 3, [1.0, 0.7, 1.4], None),
                ),
            ):
                digest, manifest, _ = study.build(store, p, "a" * 40)
                self.assertEqual(len(manifest["objects"]), 128)
                self.assertFalse(manifest["decision"]["progress_to_further_validation"])
                self.assertTrue(all(s["unattempted"] == 32 for s in manifest["summaries"].values()))
                actual, _ = study.read_result(store, digest)
                self.assertEqual(actual, manifest)
                compare = EvidenceStore(Path(directory), compare=True)
                replay, result, _ = study.build(compare, p, "a" * 40)
                self.assertEqual((replay, result), (digest, manifest))
                wrong = deepcopy(manifest)
                wrong["decision"]["progress_to_further_validation"] = True
                bad_id = store.put(json_bytes(wrong), manifest=True)
                with self.assertRaisesRegex(ValueError, "decision"):
                    study.read_result(store, bad_id)


if __name__ == "__main__":
    unittest.main()
