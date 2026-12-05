"""Independent polynomial identities, fitting references and paired evidence checks."""

from copy import deepcopy
from itertools import product
import json
from math import factorial
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.integrate import quad_vec
from scipy.special import eval_hermitenorm
from scipy.stats import norm

from nfl_value.control_variates import training_points
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from nfl_value.replicated_reference import SamplingProposal
from scripts import cubic_study as study
from scripts.cubic_controls import CubicControls, fit_all, validate_fits
from scripts.family_controls import fit_coefficients
from scripts.family_study import assess, expected_family
from scripts.family_targets import FamilyTarget, fixture as family_fixture
from test_confirmation_study import fixture as small_policy
from test_control_capacity import ExhaustedPool as CapacityExhaustedPool
from test_endpoint_controls import AnalyticProposal
from test_family_controls import integrand


def plan():
    return json.loads(Path("config/cubic-control-v1.json").read_bytes())


class ExhaustedPool(CapacityExhaustedPool):
    def __init__(self, **_kwargs):
        self.p = plan()


class CorrelatedStudentProposal(SamplingProposal):
    def components(self, method):
        return [(1.0, self.mean, self.covariance, 9)]


class CubicTests(unittest.TestCase):
    def test_component_variance_keeps_weights_and_negative_cross_covariance(self):
        from scripts.analyze_cubic_controls import component_variance, average_components

        z = np.arange(-3.5, 4.5)
        raw = np.ones((len(z), 2, 2))
        raw[:, 0, 1], raw[:, 1, 1] = z, -2 * z
        weights = np.array([0.75, 0.25])
        a = np.sum(weights[None, :, None] * raw, axis=1)
        r = dict(
            coarse={"cubic": a},
            correction=np.zeros_like(a),
            components=dict(
                coarse_components=raw, mixture_masses=weights, allocation={"counts": [16, 48]}
            ),
        )
        position = {"denominator": 0, "coordinate": 1}
        result = component_variance(r, "cubic", ["cubic"], position)
        scale = np.var(z, ddof=1) / len(z)
        np.testing.assert_allclose(result["diagonal"], [0.5625 * scale, 0.25 * scale])
        self.assertAlmostEqual(result["cross_covariance"], -0.75 * scale)
        self.assertAlmostEqual(result["total"], 0.0625 * scale)
        average = average_components([result, result])
        self.assertAlmostEqual(
            sum(average["diagonal_fractions"]) + average["cross_covariance_fraction"], 1
        )
        r["components"]["allocation"]["counts"] = [48, 16]
        self.assertEqual(
            component_variance(r, "cubic", ["cubic"], position)["total"], result["total"]
        )
        r["components"]["coarse_components"][0, 0, 1] += 0.1
        with self.assertRaisesRegex(ValueError, "conserve"):
            component_variance(r, "cubic", ["cubic"], position)

    def test_frozen_policy_binds_historical_sources_and_unchanged_limits(self):
        p = plan()
        family, parent = study.require_plan(p)
        self.assertEqual(p["trials"], 64)
        self.assertEqual(p["targets"], [20, 21, 22, 23])
        self.assertEqual(p["variants"], ["selected8", "cubic"])
        self.assertEqual(p["marginal_undercoverage_alpha"], 0.01 / 300)
        self.assertEqual(parent["maximum_target_evaluations"], 160000)
        self.assertEqual(parent["training_nodes"], 2048)
        self.assertNotEqual(p["base_seed"], family["base_seed"])
        for field, value in (
            ("trials", 32),
            ("candidate", "selected8"),
            ("maximum_candidate_combined_mse_ratio", 1.0),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.require_plan({**p, field: value})

    def test_all_cubic_terms_match_independent_hermite_gram_and_known_answer(self):
        mean = np.array([0.3, -0.2, 0.4, -0.1])
        chol = np.array([[1, 0, 0, 0], [0.2, 0.8, 0, 0], [-0.1, 0.1, 1.1, 0], [0.1, 0, -0.2, 0.9]])
        q = CorrelatedStudentProposal(mean, chol @ chol.T, np.zeros(4), np.eye(4), {})
        basis = CubicControls(q, np.zeros((1, 1, 5)))
        self.assertEqual(len(basis.triples), 20)
        nodes, weights = hermgauss(5)
        indices = np.array(list(product(range(5), repeat=4)))
        z = np.sqrt(2) * nodes[indices]
        w = np.prod(weights[indices], axis=1) / np.pi**2
        x = mean + z @ chol.T
        logq = q.logpdf(x, "stabilized-mixture")
        logphi = -np.sum(z * z, axis=1) / 2 - 2 * np.log(2 * np.pi) - np.log(np.diag(chol)).sum()
        actual = basis.features(x, logq)[:, basis.endpoint_width :]
        # Undo only the independently calculated Gaussian/full-proposal density ratio.
        actual *= np.exp(logq - logphi)[:, None]
        degrees = [np.bincount(t, minlength=4) for t in basis.triples]
        expected = np.column_stack([np.prod(eval_hermitenorm(d, z), axis=1) for d in degrees])
        np.testing.assert_allclose(actual, expected, atol=2e-13, rtol=2e-13)
        np.testing.assert_allclose(w @ actual, 0, atol=8e-15)
        gram = actual.T @ (w[:, None] * actual)
        np.testing.assert_allclose(
            gram, np.diag([np.prod([factorial(k) for k in d]) for d in degrees]), atol=8e-14
        )
        # Gaussian raw third moments give a nonzero, negative integral independently.
        polynomial = x[:, 0] ** 3 + 2 * x[:, 0] ** 2 * x[:, 1] - x[:, 1] ** 3 - 4
        mu, cov = mean, chol @ chol.T
        answer = (
            mu[0] ** 3
            + 3 * mu[0] * cov[0, 0]
            + 2 * (mu[0] ** 2 * mu[1] + mu[1] * cov[0, 0] + 2 * mu[0] * cov[0, 1])
            - mu[1] ** 3
            - 3 * mu[1] * cov[1, 1]
            - 4
        )
        self.assertLess(answer, 0)
        self.assertAlmostEqual(w @ polynomial, answer, places=12)

    def test_zero_integral_under_student_mixture_and_independent_ridge_reference(self):
        q = AnalyticProposal()
        basis = CubicControls(q, [[[0.3, 1.2]], [[-0.5, 0.8]]])

        def integrand_control(value):
            x = np.array([[value]])
            logq = q.logpdf(x, "stabilized-mixture")
            return basis.features(x, logq)[0] * np.exp(logq[0])

        answer, error = quad_vec(integrand_control, -np.inf, np.inf, epsabs=1e-10, epsrel=1e-10)
        self.assertLess(error, 1e-8)
        np.testing.assert_allclose(answer, 0, atol=3e-10)
        x, w = training_points(q, [2026120502], 256)
        logq = q.logpdf(x, "stabilized-mixture")
        y = ((-5 + x[:, 0] ** 3 + 2 * x[:, 0] ** 2) * norm.pdf(x[:, 0], -1, 1.2) / np.exp(logq))[
            :, None
        ]
        coef, _ = fit_coefficients(basis, x, w, logq, y, 1e-6)
        h = basis.features(x, logq)
        hc, yc = h - w @ h, y - w @ y
        scale = np.sqrt(w @ hc**2)
        scale = np.where(scale > 0, scale, 1)
        a, b = np.sqrt(w)[:, None] * hc / scale, np.sqrt(w)[:, None] * yc
        penalty = 1e-6 * np.linalg.norm(a, 2) ** 2
        reference = (
            np.linalg.lstsq(
                np.vstack([a, np.sqrt(penalty) * np.eye(a.shape[1])]),
                np.vstack([b, np.zeros((a.shape[1], 1))]),
                rcond=None,
            )[0]
            / scale[:, None]
        )
        np.testing.assert_allclose(coef, reference, rtol=1e-8, atol=1e-9)

        # Controls cannot change the analytic negative integral, irrespective of ridge.
        def adjusted(value):
            points = np.array([[value]])
            lq = q.logpdf(points, "stabilized-mixture")
            raw = (-5 + value**3 + 2 * value**2) * norm.pdf(value, -1, 1.2)
            return raw - float((basis.features(points, lq) @ coef)[0, 0]) * np.exp(lq[0])

        integral, error = quad_vec(adjusted, -np.inf, np.inf, epsabs=1e-10, epsrel=1e-10)
        self.assertLess(error, 1e-8)
        self.assertAlmostEqual(integral, -5.44, places=9)

    def test_shared_fit_preserves_baseline_and_rejects_basis_or_identity_corruption(self):
        p = plan()
        _, parent = study.require_plan(p)
        parent = {**parent, "training_nodes": 256}
        q, records, diagnostics, calls = AnalyticProposal(), {}, {}, []

        def f(x, logq):
            calls.append(len(x))
            return integrand(x, logq)

        fitted = fit_all(
            f,
            q,
            entropy=[2026120503],
            plan=parent,
            settings=p,
            contrasts=3,
            blocks=2,
            records=records,
            diagnostics=diagnostics,
        )
        self.assertEqual(calls, [256])
        self.assertEqual(fitted["cubic"].basis.width, fitted["selected8"].basis.width + 2)
        validate_fits(
            records,
            q,
            entropy=[2026120503],
            plan=parent,
            settings=p,
            contrasts=3,
            blocks=2,
            width=20,
        )
        for field in (
            "coefficients",
            "triples",
            "directions",
            "responses_sha256",
            "own_training_masses",
        ):
            wrong = deepcopy(records)
            if field == "coefficients":
                wrong["cubic"][field][0][0] += 0.1
            elif field == "triples":
                wrong["cubic"][field] = []
            elif field == "directions":
                wrong["cubic"][field][0][0][0] += 0.1
            elif field == "own_training_masses":
                wrong["cubic"][field][0] = 0
            else:
                wrong["cubic"][field] = "0" * 64
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_fits(
                    wrong,
                    q,
                    entropy=[2026120503],
                    plan=parent,
                    settings=p,
                    contrasts=3,
                    blocks=2,
                    width=20,
                )

    def test_new_known_answers_match_reversed_convolution(self):
        p = plan()
        family, _ = study.require_plan(p)
        for i in p["new_geometries"]:
            target = FamilyTarget(p["new_targets"][str(i)], family["family"])
            for b, truth in enumerate(target.exact()):
                means = (target.means + target.shifts[b] * target.direction) @ target.contrasts.T
                np.testing.assert_allclose(truth["mean"], target.probabilities @ means, atol=2e-15)
                for j in (0, 3, 7):
                    for key, probability in (("low", 0.025), ("high", 0.975)):
                        self.assertAlmostEqual(
                            target.cdf(truth[key][j], b, j, reverse=True), probability, places=9
                        )

    def test_shared_engine_conserves_work_domains_and_retains_failed_fits(self):
        p = plan()
        family, full = study.require_plan(p)
        parent, _ = small_policy()
        target, initial, truths, masses, f = family_fixture(16, family, full)
        record, _ = study.trial(target, initial, truths, masses, f, p, parent, 16, 2026120504)
        self.assertEqual(record["status"], "complete", record.get("error"))
        study.validate_record(record, initial, truths, masses, p, parent, 16, 2026120504)
        self.assertNotEqual(record["entropy"], record["fitting_entropy"])
        for field in ("coarse", "work", "components"):
            wrong = deepcopy(record)
            if field == "coarse":
                wrong[field]["cubic"][0][0] += 0.1
            elif field == "work":
                wrong[field]["counts"]["fine_evaluation"] += 1
                wrong[field]["total"] += 1
            else:
                wrong[field]["pilot_entropy"] = wrong["entropy"]
            with self.subTest(field=field), self.assertRaises(ValueError):
                study.validate_record(wrong, initial, truths, masses, p, parent, 16, 2026120504)
        with patch(
            "scripts.cubic_controls.CubicControls", side_effect=ValueError("forced cubic failure")
        ):
            failed, _ = study.trial(target, initial, truths, masses, f, p, parent, 16, 2026120505)
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["failed_stage"], "shared_fits")
        self.assertEqual(set(failed["fits"]), {"selected8"})
        study.validate_record(failed, initial, truths, masses, p, parent, 16, 2026120505)

    def test_full_immutable_lifecycle_and_incomplete_study_cannot_pass(self):
        p = plan()
        with tempfile.TemporaryDirectory() as directory:
            store = EvidenceStore(Path(directory))
            with (
                patch("scripts.cubic_study.ProcessPoolExecutor", ExhaustedPool),
                patch(
                    "scripts.cubic_study.fixture",
                    return_value=(None, None, [{"mean": [0.0] * 8}] * 3, [1.0, 0.7, 1.4], None),
                ),
            ):
                digest, manifest, _ = study.build(store, p, "a" * 40)
                self.assertEqual(len(manifest["objects"]), 256)
                self.assertFalse(manifest["decision"]["progress_to_further_validation"])
                self.assertTrue(all(s["unattempted"] == 64 for s in manifest["summaries"].values()))
                actual, _ = study.read_result(store, digest)
                self.assertEqual(actual, manifest)
                replay, result, _ = study.build(
                    EvidenceStore(Path(directory), compare=True), p, "a" * 40
                )
                self.assertEqual((replay, result), (digest, manifest))
                wrong = deepcopy(manifest)
                wrong["decision"]["progress_to_further_validation"] = True
                bad_id = store.put(json_bytes(wrong), manifest=True)
                with self.assertRaisesRegex(ValueError, "decision"):
                    study.read_result(store, bad_id)

    def test_diagnosis_uses_same_late_prior_coordinate_and_keeps_shared_failure(self):
        from scripts.analyze_cubic_controls import analyze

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
            components=dict(
                coarse_components=np.tile(values, (1, len(p["variants"])))[:, None, :].tolist(),
                mixture_masses=[1.0],
                allocation={"counts": [2048]},
            ),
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
        with patch("scripts.analyze_cubic_controls.read_result", return_value=(manifest, {})):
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


if __name__ == "__main__":
    unittest.main()
