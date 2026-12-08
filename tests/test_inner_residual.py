"""Independent expectation/variance answers and complete paired evidence contracts."""

from copy import deepcopy
from concurrent.futures import Future
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

import numpy as np
from numpy.polynomial import Polynomial
from numpy.polynomial.legendre import leggauss
from scipy.special import ndtr
from scipy.stats import multivariate_t, t

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore
from nfl_value.two_level_reference import sampling_hash
from scripts import inner_residual_study as study
from scripts.family_targets import fixture as family_fixture
from scripts.inner_residual import integrate, interpolate, profiles
from test_conditional_axis import TwoNormals
from test_confirmation_study import fixture as small_policy


def plan():
    return json.loads(Path(study.CONFIG).read_bytes())


class ResidualTests(unittest.TestCase):
    def test_signed_delta_variance_retains_covariance_and_own_mass(self):
        from scripts.analyze_inner_residual import variance_parts

        z = np.arange(-3.5, 4.5)
        H = np.column_stack([np.full(8, 2.0), -4 + z])
        R = np.column_stack([np.zeros(8), -2 * z])
        C = np.column_stack([np.zeros(8), 0.5 * z])
        row = dict(anchor=H, residual=R, correction=C, coarse={"selected8": H})
        result = variance_parts(row, dict(coordinate=1, denominator=0))
        scale = np.var(z, ddof=1) / 8 / 4
        self.assertAlmostEqual(result["variance"], 0.25 * scale)
        self.assertAlmostEqual(result["baseline_variance"], 2.25 * scale)
        self.assertAlmostEqual(result["signed_terms"]["twice_anchor_residual"], -4 * scale)
        self.assertAlmostEqual(sum(result["signed_terms"].values()), result["variance"])
        with self.assertRaises(ValueError):
            variance_parts({**row, "anchor": -H}, dict(coordinate=1, denominator=0))

    def test_student_marginal_and_conditional_uniforms_have_known_bounded_moments(self):
        class SingleT:
            def components(self, _):
                return [(1.0, np.array([1.0, -2.0]), np.array([[2.0, 0.6], [0.6, 1.0]]), 5)]

            def logpdf(self, x, _):
                return multivariate_t.logpdf(x, [1, -2], [[2, 0.6], [0.6, 1]], df=5)

        def f(x, _):
            a = t.cdf((x[:, 0] - 1) / np.sqrt(2), 5)
            location = -2 + 0.3 * (x[:, 0] - 1)
            scale = np.sqrt((1 - 0.6**2 / 2) * (5 + (x[:, 0] - 1) ** 2 / 2) / 6)
            b = t.cdf((x[:, 1] - location) / scale, 6)
            return np.column_stack([a, a**2, b**2 - 1, a * b])

        result = integrate(
            f, SingleT(), axis=1, anchors=7, counts=[256], replicates=16, entropy=[918214]
        )
        np.testing.assert_allclose(
            result["coarse"].mean(axis=0), [0.5, 1 / 3, -2 / 3, 0.25], atol=0.001
        )

    def test_new_known_answers_verify_independent_moments_and_reversed_endpoints(self):
        p = plan()
        previous, family, parent = study.require_plan(p)
        for index in p["new_geometries"]:
            target, _, truths, _, _ = study.fixture(index, p, previous, family, parent)
            for b, truth in enumerate(truths):
                means = (target.means + target.shifts[b] * target.direction) @ target.contrasts.T
                np.testing.assert_allclose(truth["mean"], target.probabilities @ means, atol=2e-15)
            self.assertLess(study.truth_check(target, truths, p)["maximum_error"], 1e-8)

    def test_piecewise_expectation_and_variance_against_polynomial_antiderivatives(self):
        m = 7
        knots = (np.arange(m) + 0.5) / m
        f = Polynomial([-2, 0.3, 4, -1.7])
        endpoints = np.r_[0, knots, 1]
        nodes, weights = leggauss(8)
        expected_h = expected_r = expected_r2 = 0.0
        observed_mean = observed_second = 0.0
        integral_f = f.integ()(1) - f.integ()(0)
        for j, (lo, hi) in enumerate(zip(endpoints[:-1], endpoints[1:])):
            h = (
                Polynomial([f(knots[0 if j == 0 else -1])])
                if j in (0, m)
                else Polynomial(
                    [
                        f(knots[j - 1]) - knots[j - 1] * (f(knots[j]) - f(knots[j - 1])) * m,
                        (f(knots[j]) - f(knots[j - 1])) * m,
                    ]
                )
            )
            r = f - h
            area = lambda p: p.integ()(hi) - p.integ()(lo)
            expected_h += area(h)
            expected_r += area(r)
            expected_r2 += area(r * r)
            u = (lo + hi) / 2 + (hi - lo) / 2 * nodes
            a = np.tile(f(knots)[None, :, None], (len(u), 1, 1))
            H, h_u = interpolate(a, u)
            np.testing.assert_allclose(h_u[:, 0], h(u), atol=2e-15)
            estimate = H[:, 0] + f(u) - h_u[:, 0]
            observed_mean += np.dot(weights, estimate) * (hi - lo) / 2
            observed_second += np.dot(weights, (estimate - integral_f) ** 2) * (hi - lo) / 2
        self.assertAlmostEqual(expected_h, f(knots).mean(), places=13)
        self.assertAlmostEqual(expected_h + expected_r, integral_f, places=13)
        self.assertAlmostEqual(observed_mean, integral_f, places=13)
        self.assertAlmostEqual(observed_second, expected_r2 - expected_r**2, places=13)
        self.assertGreater(abs(expected_r), 1e-4)  # Fixed approximation alone is biased.
        self.assertLess(observed_mean, 0)  # Negative contribution is preserved.

    def test_conditional_control_is_subtracted_and_full_mixture_is_used(self):
        q = TwoNormals()
        checked = []

        def f(x, logq):
            np.testing.assert_array_equal(logq, q.logpdf(x, "stabilized-mixture"))
            checked.append(len(x))
            return np.column_stack([np.ones(len(x)), ndtr(x[:, 1]) ** 2 - 2])

        control = SimpleNamespace(
            basis=SimpleNamespace(sampling_sha256=sampling_hash(q)),
            adjustment=lambda x, _: np.column_stack([x[:, 0] - 0.25, -2 * (x[:, 0] - 0.25)]),
        )
        y, u = [[-2.0], [1.0]], [0.1, 0.9]
        H, r = profiles(f, q, 0, 1, y, u, 7)
        a, b = profiles(f, q, 0, 1, y, u, 7, control)
        np.testing.assert_allclose(a, H - [[-2.25, 4.5], [0.75, -1.5]], atol=2e-15)
        np.testing.assert_allclose(b, r, atol=2e-15)
        self.assertEqual(checked, [16, 16])
        control.basis.sampling_sha256 = "0" * 64
        with self.assertRaisesRegex(ValueError, "different proposal"):
            profiles(f, q, 0, 1, y, u, 7, control)

    def test_component_probability_weighting_cost_independence_and_exact_replay(self):
        calls = []

        def f(x, q):
            calls.append(len(x))
            u = ndtr(x[:, 1])
            return np.column_stack([np.ones(len(x)), 3 * u**2 - 2, -(u**3)])

        options = dict(axis=1, anchors=7, counts=[32, 16], replicates=16, entropy=[918211, 21])
        result = integrate(f, TwoNormals(), **options)
        self.assertEqual(sum(calls), 16 * 48 * 8)
        self.assertEqual(result["target_evaluations"], sum(calls))
        np.testing.assert_array_equal(result["coarse"], result["anchor"] + result["residual"])
        np.testing.assert_allclose(result["coarse"].mean(axis=0), [1, -1, -0.25], atol=0.0005)
        np.testing.assert_array_equal(
            result["coarse"], integrate(f, TwoNormals(), **options)["coarse"]
        )
        self.assertFalse(
            np.array_equal(
                result["coarse"],
                integrate(f, TwoNormals(), **{**options, "entropy": [918211, 22]})["coarse"],
            )
        )
        # Constants differ by component through a retained coordinate. Unequal
        # allocation must retain original 1/4, 3/4 probability weights.
        with patch(
            "scripts.inner_residual.profiles",
            side_effect=lambda f, q, j, a, y, u, m, c: (
                np.full((len(y), 1), [-3, 1][j]),
                np.zeros((len(y), 1)),
            ),
        ):
            np.testing.assert_array_equal(integrate(f, TwoNormals(), **options)["coarse"], 0)

    def test_invalid_inputs_and_nonfinite_outputs_are_explicit(self):
        q = TwoNormals()
        options = dict(axis=1, anchors=7, counts=[4, 8], replicates=2, entropy=[81911])
        f = lambda x, q: np.ones((len(x), 1))
        for change in ({"anchors": 1}, {"counts": [3, 8]}, {"replicates": 1}, {"entropy": []}):
            with self.assertRaises(ValueError):
                integrate(f, q, **{**options, **change})
        with self.assertRaises(ValueError):
            profiles(lambda x, q: np.full((len(x), 1), np.nan), q, 0, 1, [[0]], [0.5], 7)
        for u in ([0], [1], [np.nan]):
            with self.assertRaises(ValueError):
                interpolate(np.ones((1, 7, 1)), u)

    def test_lossless_codec_detects_hash_size_stream_and_canonical_corruption(self):
        value = dict(negative=-1.45, missing=None, zero=0.0, fine=[0.1, 1e-15])
        with TemporaryDirectory() as directory:
            store = EvidenceStore(directory)
            body, logical, size = study.encode(value)
            entry = dict(sha256=store.put(body), logical_sha256=logical, logical_bytes=size)
            self.assertEqual(study.decode(store, entry), value)
            self.assertEqual(study.decode(EvidenceStore(directory, compare=True), entry), value)
            for raw in (body[:-1], body + b"trailing", b"invalid", zlib.compress(b"{}" * 1000)):
                wrong = {**entry, "sha256": store.put(raw)}
                with self.assertRaises(ValueError):
                    study.decode(store, wrong)
            for wrong in (
                {**entry, "logical_bytes": size + 1},
                {**entry, "logical_sha256": "0" * 64},
            ):
                with self.assertRaises(ValueError):
                    study.decode(store, wrong)
            noncanonical = b'{"zero":0}'
            with self.assertRaisesRegex(ValueError, "canonical"):
                study.decode(
                    store,
                    dict(
                        sha256=store.put(zlib.compress(noncanonical)),
                        logical_sha256=sha256(noncanonical),
                        logical_bytes=len(noncanonical),
                    ),
                )

    def test_frozen_design_work_cap_and_candidate_failure_preserve_comparator(self):
        p = plan()
        _, family, full = study.require_plan(p)
        with self.assertRaises(ValueError):
            study.require_plan({**p, "anchors": 15})
        parent, _ = small_policy()
        parent.update(nodes_per_replicate=256, allocation_minimum_nodes=32)
        target, initial, truths, masses, f = family_fixture(18, family, full)
        args = target, initial, truths, masses, f, p, parent, 18, 918212
        row, _ = study.trial(*args)
        self.assertEqual(row["status"], "complete", row.get("error"))
        validate = lambda row: study.validate_record(
            row, initial, truths, masses, p, parent, 18, 918212
        )
        validate(row)
        for field in ("coarse", "work", "assessment", "counts", "standalone", "residual"):
            wrong = deepcopy(row)
            if field == "coarse":
                wrong["coarse"]["inner_residual"][0][0] += 1
            elif field == "work":
                wrong["work"]["total"] += 1
                wrong["work"]["counts"]["fine_evaluation"] += 1
            elif field == "assessment":
                wrong["assessments"]["selected8"]["status"] = "invented"
            elif field == "counts":
                wrong["outer_counts"][0] *= 2
            elif field == "standalone":
                wrong["standalone_target_calls"] += 1
            else:
                wrong["residual"][0][0] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(wrong)
        with patch(
            "scripts.inner_residual_study.integrate",
            side_effect=ValueError("forced candidate failure"),
        ):
            failed, _ = study.trial(*args)
        self.assertEqual(failed["failed_stage"], "inner_residual")
        self.assertEqual(failed["assessments"]["selected8"], row["assessments"]["selected8"])
        validate(failed)
        late = {
            **row,
            "status": "failed",
            "failed_stage": "inner_residual",
            "error": "time limit",
            "trial": 0,
        }
        summarized = study.summarize({"18": [late]}, {**p, "targets": [18], "trials": 1})
        self.assertEqual(summarized["selected8/18"]["complete"], 1)
        self.assertEqual(summarized["inner_residual/18"]["failed"], 1)
        capped = {**p, "maximum_shared_target_evaluations": 1}
        stopped, _ = study.trial(target, initial, truths, masses, f, capped, parent, 18, 918212)
        self.assertEqual(stopped["status"], "failed")
        self.assertEqual(stopped["work"]["total"], 0)

    def test_storage_stops_retain_denominator_and_replay_without_new_evaluations(self):
        p = plan()
        with TemporaryDirectory() as directory:
            output = EvidenceStore(directory)
            # No process is submitted or numerical fixture evaluated when the
            # disk cannot preserve a complete maximum-sized in-flight record.
            with patch(
                "scripts.inner_residual_study.shutil.disk_usage",
                return_value=SimpleNamespace(
                    free=p["minimum_free_bytes"] + 2 * study.MANIFEST_RESERVE
                ),
            ):
                digest, manifest, _ = study.build(output, p, "a" * 40)
            self.assertEqual(len(manifest["objects"]), 256)
            self.assertFalse(manifest["decision"]["progress_to_further_validation"])
            self.assertTrue(all(s["unattempted"] == 64 for s in manifest["summaries"].values()))
            stops = study.replay_stops(output, manifest)
            self.assertEqual(len(stops), 256)
            self.assertEqual(set(stops.values()), {"storage limit"})

            class SkippedPool:
                def __init__(self, **kwargs):
                    pass

                def __enter__(self):
                    return self

                def __exit__(self, *_):
                    pass

                def submit(self, function, job):
                    i, j, _, reason = job
                    if not reason:
                        raise AssertionError("read-only replay started previously skipped work")
                    future = Future()
                    future.set_result((study.unattempted_object(p, i, j, reason), {}))
                    return future

            with patch("scripts.inner_residual_study.ProcessPoolExecutor", SkippedPool):
                replay, restored, _ = study.build(
                    EvidenceStore(directory, compare=True), p, "a" * 40, stops=stops
                )
            self.assertEqual((replay, restored), (digest, manifest))
            obj = study.unattempted_object(p, 20, 0, "storage limit")
            study.validate_record(obj["record"], None, None, None, p, None, 20, 0)
            obj["record"]["work"] = {"total": 1}
            with self.assertRaisesRegex(ValueError, "hide attempted"):
                study.validate_record(obj["record"], None, None, None, p, None, 20, 0)
            with self.assertRaisesRegex(ValueError, "read-only"):
                study.build(output, p, "a" * 40, stops=stops)
            self.assertEqual(sha256(json_bytes(manifest)), digest)


if __name__ == "__main__":
    unittest.main()
