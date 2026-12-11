import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

import numpy as np
from scipy.integrate import quad
from scipy.special import logsumexp
from scipy.stats import multivariate_normal, multivariate_t, norm, t

from nfl_value.component_allocation import weighted_total
from nfl_value.ingestion import json_bytes
from nfl_value.mode_proposal import Work
from nfl_value.powered_reference import EvidenceStore
from scripts.conditional_axis import (
    conditional_parameters,
    conditional_points,
    integrate_profiles,
    replicate_integrals,
)
from scripts.conditional_axis_study import (
    assessment,
    build,
    profile,
    read_result,
    require_plan,
    summarize,
)
from scripts.analyze_conditional_axis import coordinate, diagnose


class TwoNormals:
    mean = np.zeros(2)

    def components(self, _method):
        return [
            (0.25, np.array([-2.0, 0.0]), np.eye(2), None),
            (0.75, np.array([1.0, 0.0]), np.eye(2), None),
        ]

    def logpdf(self, points, method):
        return logsumexp(
            np.stack(
                [
                    np.log(m) + multivariate_normal.logpdf(points, mean=mu, cov=c)
                    for m, mu, c, _ in self.components(method)
                ]
            ),
            axis=0,
        )


class ConditionalAxisTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(Path("config/conditional-axis-v1.json").read_bytes())

    def test_conditional_density_factorization_all_axes(self):
        mean = np.array([1.0, -2.0, 0.3])
        covariance = np.array([[2.0, 0.4, -0.2], [0.4, 1.0, 0.3], [-0.2, 0.3, 1.5]])
        points = np.array([[0.2, -1.0, 3.0], [2.0, 0.3, -4.0]])
        for df in (None, 5):
            for axis in range(3):
                keep = [i for i in range(3) if i != axis]
                _, location, scale, conditional_df = conditional_parameters(
                    (1, mean, covariance, df), axis, points[:, keep]
                )
                if df is None:
                    joint = multivariate_normal.logpdf(points, mean, covariance)
                    marginal = multivariate_normal.logpdf(
                        points[:, keep], mean[keep], covariance[np.ix_(keep, keep)]
                    )
                    conditional = norm.logpdf(points[:, axis], location, scale)
                else:
                    joint = multivariate_t.logpdf(points, mean, covariance, df)
                    marginal = multivariate_t.logpdf(
                        points[:, keep], mean[keep], covariance[np.ix_(keep, keep)], df
                    )
                    conditional = t.logpdf(points[:, axis], conditional_df, location, scale)
                np.testing.assert_allclose(joint - marginal, conditional, rtol=1e-12, atol=1e-12)

    def test_conditional_moments_against_joint_density_integral(self):
        mean, covariance = np.array([-0.7, 1.2]), np.array([[1.5, 0.6], [0.6, 2.0]])
        for df in (None, 5):
            _, location, scale, cdf = conditional_parameters((1, mean, covariance, df), 1, [[2.1]])
            joint = (
                multivariate_normal(mean, covariance)
                if df is None
                else multivariate_t(mean, covariance, df)
            )
            marginal = (
                norm(mean[0], np.sqrt(covariance[0, 0]))
                if df is None
                else t(df, mean[0], np.sqrt(covariance[0, 0]))
            )
            density = lambda x: joint.pdf([2.1, x]) / marginal.pdf(2.1)
            mass = quad(density, -np.inf, np.inf, epsabs=1e-10)[0]
            first = quad(lambda x: x * density(x), -np.inf, np.inf, epsabs=1e-10)[0]
            variance = quad(
                lambda x: (x - location[0]) ** 2 * density(x), -np.inf, np.inf, epsabs=1e-10
            )[0]
            self.assertAlmostEqual(mass, 1.0, places=9)
            self.assertAlmostEqual(first, location[0], places=9)
            self.assertAlmostEqual(
                variance, scale[0] ** 2 * (1 if cdf is None else cdf / (cdf - 2)), places=9
            )

    def test_component_weights_negative_integral_and_replay(self):
        # A zero mixture integral can have nonzero conditional/component terms.
        function = lambda x, q: np.column_stack([np.ones(len(x)), x[:, 0] - 3, x[:, 0] - 0.25])
        kwargs = dict(
            axis=0,
            order=16,
            counts=[4, 16],
            replicates=8,
            entropy=[901, 12],
            maximum_evaluations=2560,
        )
        result = replicate_integrals(function, TwoNormals(), **kwargs)
        np.testing.assert_allclose(result["values"], np.tile([1.0, -2.75, 0.0], (8, 1)), atol=1e-14)
        np.testing.assert_allclose(
            result["components"][:, :, 2], np.tile([-2.25, 0.75], (8, 1)), atol=1e-14
        )
        np.testing.assert_array_equal(
            result["values"], weighted_total(result["components"], [0.25, 0.75])
        )
        np.testing.assert_array_equal(
            result["values"], replicate_integrals(function, TwoNormals(), **kwargs)["values"]
        )
        self.assertEqual(result["target_evaluations"], 2560)
        self.assertFalse(result["inner_error_included"])
        self.assertFalse(result["numerical_certified"])
        with self.assertRaisesRegex(ValueError, "work budget"):
            replicate_integrals(function, TwoNormals(), **{**kwargs, "maximum_evaluations": 2559})

    def test_full_mixture_density_used(self):
        observed = []
        sampling = TwoNormals()

        def function(x, q):
            observed.append((x.copy(), q.copy()))
            return np.ones((len(x), 1))

        value = integrate_profiles(function, sampling, 0, 0, [[0.2]], 16)
        np.testing.assert_allclose(value, [[1.0]])
        np.testing.assert_array_equal(
            observed[0][1], sampling.logpdf(observed[0][0], "stabilized-mixture")
        )
        self.assertFalse(
            np.allclose(
                observed[0][1], multivariate_normal.logpdf(observed[0][0], [-2, 0], np.eye(2))
            )
        )

    def test_known_profile_reference_and_inner_work(self):
        # Each prior block has its own mass; the negative mean stays signed.
        masses = [1.0, 0.7, 1.4]

        def function(x, q):
            basic = np.column_stack(
                [np.ones(len(x)), -2 + x[:, 1], norm.cdf(x[:, 1] - 2), norm.cdf(x[:, 1] + 2)]
            )
            plain = np.column_stack(
                [*[m * basic for m in masses], *[m * norm.cdf(x[:, 1] + 1.5) for m in masses]]
            )
            return np.column_stack([plain, plain])

        budget = Work(dict(maximum_target_evaluations=30000, maximum_seconds_per_trial=60))
        result = profile(function, TwoNormals(), 0, [[-2.0]], 1, 3, self.plan, budget)
        self.assertEqual(result["status"], "complete")
        self.assertTrue(result["assessment"]["reference_verified"])
        exact = np.r_[
            np.concatenate(
                [m * np.array([1, -2, norm.cdf(-np.sqrt(2)), norm.cdf(np.sqrt(2))]) for m in masses]
            ),
            [m * norm.cdf(1.5 / np.sqrt(2)) for m in masses],
        ]
        for reference in result["references"]:
            np.testing.assert_allclose(
                reference["value"], np.tile(exact, 2), rtol=1e-10, atol=1e-10
            )
        self.assertEqual(result["work"]["counts"]["inner_16"], 16)
        self.assertEqual(result["work"]["counts"]["inner_32"], 32)
        self.assertEqual(result["work"]["total"], budget.total)
        tampered = copy.deepcopy(result)
        tampered["approximations"]["32"][9] += 0.7
        self.assertIn(
            9, assessment(tampered, 1, 3, self.plan)["rules"]["32"]["failing_coordinates"]
        )
        tampered["references"][0]["error"] = 0.1
        self.assertFalse(assessment(tampered, 1, 3, self.plan)["reference_verified"])

    def test_reference_failure_is_retained_not_a_feasibility_pass(self):
        plan = {**self.plan, "maximum_reference_evaluations_per_profile": 1}
        budget = Work(dict(maximum_target_evaluations=1000, maximum_seconds_per_trial=60))
        row = profile(
            lambda x, q: np.ones((len(x), 30)), TwoNormals(), 0, [[0]], 1, 3, plan, budget
        )
        self.assertEqual(row["status"], "failed")
        self.assertIn("reference budget", row["error"])
        self.assertEqual(row["work"]["total"], 49)
        result = summarize([], [row], plan)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(
            result["next_decision"], "stop_broad_comparison_inner_accuracy_not_established"
        )

    def test_invalid_laws_points_integrands_and_policy_rejected(self):
        part = (1, np.zeros(2), np.eye(2), 5)
        for axis, retained in ((True, [[0]]), (2, [[0]]), (1, [[np.nan]]), (1, [[0, 1]])):
            with self.assertRaises(ValueError):
                conditional_parameters(part, axis, retained)
        for u in ([0], [1], [np.nan]):
            with self.assertRaises(ValueError):
                conditional_points(part, 0, [[0]], u)
        with self.assertRaises(ValueError):
            integrate_profiles(
                lambda x, q: np.full((len(x), 1), np.nan), TwoNormals(), 0, 0, [[0]], 16
            )
        require_plan(self.plan)
        with self.assertRaises(ValueError):
            require_plan({**self.plan, "axis": 0})
        self.assertEqual(
            json_bytes(self.plan),
            json_bytes(json.loads(Path("config/conditional-axis-v1.json").read_bytes())),
        )

    def test_failed_setup_full_lifecycle_and_tamper_detection(self):
        with (
            TemporaryDirectory() as directory,
            patch(
                "scripts.conditional_axis_study.fit_protective_mixture",
                side_effect=ValueError("deliberate fit failure"),
            ),
        ):
            store = EvidenceStore(directory)
            digest, manifest = build(self.plan, store, revision="test-fixture")
            self.assertEqual(manifest["summary"]["requested"], 144)
            self.assertEqual(manifest["summary"]["unattempted"], 144)
            self.assertFalse(manifest["summary"]["rules"]["32"]["profile_feasible"])
            read_result(store, digest, self.plan)
            replay, _ = build(
                self.plan, EvidenceStore(directory, compare=True), revision="test-fixture"
            )
            self.assertEqual(replay, digest)
            tampered = copy.deepcopy(manifest)
            tampered["summary"]["rules"]["32"]["profile_feasible"] = True
            other = store.put(json_bytes(tampered), manifest=True)
            with self.assertRaisesRegex(ValueError, "decision does not reconstruct"):
                read_result(store, other, self.plan)
            path = store._path(manifest["objects"][0])
            path.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                read_result(store, digest, self.plan)

    def test_diagnosis_separates_verified_error_from_bad_reference(self):
        self.assertEqual(
            coordinate(150), dict(channel="controlled", prior=2, functional="mean", contrast=0)
        )
        self.assertEqual(
            coordinate(197),
            dict(channel="controlled", prior=2, functional="wrong_endpoint", contrast=7),
        )
        rows = []
        for verified, magnitude in ((True, 2.0), (False, 1e6)):
            ratio = [0.0] * 198
            ratio[150] = magnitude
            rule = dict(
                passed=False,
                tolerance_ratio=ratio,
                normalized_absolute_error=ratio,
                failing_coordinates=[150],
            )
            rows.append(
                dict(
                    status="complete",
                    target=20,
                    component=0,
                    profile=len(rows),
                    assessment=dict(reference_verified=verified, rules={"16": rule, "32": rule}),
                )
            )
        manifest = dict(
            summary={}, work={}, cases=[dict(target=20, work_projection={}, setup_work={})]
        )
        result = diagnose(manifest, rows, self.plan)["cases"][0]
        self.assertEqual(len(result["unverified_references"]), 1)
        self.assertEqual(len(result["rules"]["32"]["worst_profiles"]), 1)
        self.assertEqual(result["rules"]["32"]["worst_profiles"][0]["tolerance_ratio"], 2.0)


if __name__ == "__main__":
    unittest.main()
