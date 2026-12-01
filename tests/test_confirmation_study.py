"""Frozen fresh evidence, streamed numerical equivalence and complete failure retention."""

from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from nfl_value.coarse_control_study import archive, kernel_hash
from nfl_value.confirmation_study import build, require_plan, validated_cases
from nfl_value.ingestion import SnapshotStore, json_bytes
from nfl_value.mode_preflight import (
    FreshCurvedTarget,
    FreshMixtureTarget,
    experiment,
    repaired_work_plan,
    validate_plan,
)
from nfl_value.study_blocks import put_case
from nfl_value.tail_controls import tail_proposal
from test_coarse_work import Toy


def plan():
    return json.loads(Path("config/repaired-work-preflight-v1.json").read_text())


def fixture():
    p = plan()
    p.update(
        known_targets=[0, 1],
        trials=3,
        search_nodes=64,
        starts=4,
        ratio_starts=2,
        em_nodes=128,
        em_steps=2,
        mass_pilot_nodes=128,
        training_nodes=128,
        replicates=8,
        nodes_per_replicate=128,
        correction_nodes_per_replicate=16,
        allocation_component_nodes=4,
        allocation_minimum_nodes=2,
    )
    initial = tail_proposal()
    return p, {i: (Toy(), initial, {}) for i in p["known_targets"]}


class ConfirmationTests(unittest.TestCase):
    def test_fresh_answers_match_moments_and_reversed_convolution(self):
        import numpy as np
        from scipy.integrate import quad
        from scipy.stats import norm, t

        p = plan()
        for i in (16, 17):
            spec = p["fresh_targets"][str(i)]
            target = (FreshCurvedTarget if i == 16 else FreshMixtureTarget)(spec)
            answer = target.exact()
            center = sum(w * m for w, m in zip(target.probabilities, target.means))
            covariance = sum(
                w * (c + np.outer(m - center, m - center))
                for w, m, c in zip(target.probabilities, target.means, target.covariances)
            )
            np.testing.assert_allclose(answer["mean"], target.contrasts @ center, atol=1e-14)
            np.testing.assert_allclose(
                answer["sd"] ** 2,
                np.diag(target.contrasts @ covariance @ target.contrasts.T)
                + target.noise * 20 / 18,
                rtol=1e-13,
            )
            # The producer integrates a Student-t CDF against normal density.
            # Reverse that convolution: normal CDF against Student-t density,
            # over the full real line. Curvature preserves latent normal mass.
            for label, probability in (("low", 0.025), ("high", 0.975)):
                for j, contrast in enumerate(target.contrasts):
                    mass, error = 0.0, 0.0
                    for w, m, c in zip(target.probabilities, target.means, target.covariances):
                        mean, sd = contrast @ m, np.sqrt(contrast @ c @ contrast)
                        value, bound = quad(
                            lambda z: (
                                t.pdf(z, 20)
                                * norm.cdf(
                                    (answer[label][j] - mean - np.sqrt(target.noise[j]) * z) / sd
                                )
                            ),
                            -np.inf,
                            np.inf,
                            epsabs=1e-11,
                            epsrel=1e-11,
                        )
                        mass += w * value
                        error += w * bound
                    with self.subTest(target=i, endpoint=label, contrast=j):
                        self.assertLess(error, 1e-9)
                        self.assertAlmostEqual(mass, probability, delta=1e-9)

    def test_frozen_single_candidate_freshness_and_policy(self):
        p = plan()
        validate_plan(p)
        require_plan(p)
        self.assertEqual(p["known_targets"], list(range(18)))
        self.assertEqual(p["trials"] * len(p["known_targets"]), 2304)
        self.assertEqual(p["consumed_targets"], list(range(16)))
        self.assertEqual(p["new_geometry_targets"], [16, 17])
        old = json.loads(Path("config/coarse-work-preflight-v1.json").read_text())
        self.assertNotEqual(p["base_seed"], old["base_seed"])
        for key in (
            "endpoint_control",
            "training_nodes",
            "replicates",
            "relative_ridge",
            "correction_nodes_per_replicate",
            "reference_mean_tolerance_sd",
            "reference_endpoint_cdf_tolerance",
            "minimum_precision_fraction",
        ):
            self.assertEqual(p[key], old[key])
        self.assertEqual(p["nodes_per_replicate"], 2048)
        self.assertEqual(p["control_svd_policy"], "gesdd_then_verified_gesvd_v1")
        for key, value in [
            ("control_svd_policy", "primary"),
            ("trials", 32),
            ("known_targets", list(range(16))),
            ("base_seed", old["base_seed"]),
            ("nodes_per_replicate", 4096),
            ("ranking_ready", True),
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "frozen"):
                require_plan({**p, key: value})
        for i in (16, 17):
            spec = p["fresh_targets"][str(i)]
            target = (FreshCurvedTarget if i == 16 else FreshMixtureTarget)(spec)
            self.assertEqual(len(target.exact()["mean"]), 2)
        self.assertFalse(repaired_work_plan(old))

    def test_streamed_records_match_existing_engine_and_reject_corruption(self):
        p, fixtures = fixture()
        with (
            patch("nfl_value.confirmation_study.validate_plan"),
            patch("nfl_value.mode_preflight.validate_plan"),
            patch("nfl_value.confirmation_study.inputs", return_value=fixtures),
            patch("nfl_value.mode_preflight.inputs", return_value=fixtures),
            tempfile.TemporaryDirectory() as folder,
        ):
            expected, _ = experiment(p)
            limit = (
                max(len(json_bytes([r])) for c in expected["cases"] for r in c["records"]) + 5000
            )
            self.assertTrue(all(len(json_bytes(c)) > limit for c in expected["cases"]))
            output = SnapshotStore(folder)
            with patch("nfl_value.ingestion.MAX_DOWNLOAD_BYTES", limit):
                rid, m, _ = build(output, p, "a" * 40, kernel_hash())
                self.assertEqual(list(validated_cases(output, rid)), expected["cases"])
                self.assertEqual(m["screen_passed"], expected["screen_passed"])
                repeated, _, _ = build(output, p, "a" * 40, kernel_hash())
                self.assertEqual(repeated, rid)
                self.assertTrue(
                    all(x.stat().st_size <= limit for x in (Path(folder) / "objects").iterdir())
                )
                for change in ("omit", "reverse", "summary", "policy", "kernel", "admission"):
                    bad = deepcopy(m)
                    if change == "omit":
                        bad["cases"].pop()
                    elif change == "reverse":
                        bad["cases"].reverse()
                    elif change == "summary":
                        bad["screen_passed"] = not bad["screen_passed"]
                    elif change == "policy":
                        bad["plan"]["control_svd_policy"] = "primary"
                    elif change == "kernel":
                        bad["kernel_sha256"] = "0" * 64
                    else:
                        bad["ranking_ready"] = True
                    with self.assertRaises(ValueError, msg=change):
                        list(validated_cases(output, output.put(json_bytes(bad), manifest=True)))
                bad = deepcopy(expected["cases"][0])
                bad["records"][0]["fit"]["control_svd"]["fallback"] = "yes"
                corrupted = deepcopy(m)
                corrupted["cases"][0]["object"] = put_case(output, bad)
                with self.assertRaises(ValueError):
                    list(validated_cases(output, output.put(json_bytes(corrupted), manifest=True)))
                index = json.loads(output.read(m["cases"][0]["object"]))
                (Path(folder) / "objects" / index["blocks"][0]["sha256"]).write_bytes(b"corrupt")
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    list(validated_cases(output, rid))

    def test_exhausted_budget_retains_every_requested_trial_and_blocks_nfl(self):
        p, fixtures = fixture()
        p["maximum_seconds_total"] = 0
        with (
            patch("nfl_value.confirmation_study.validate_plan"),
            patch("nfl_value.confirmation_study.inputs", return_value=fixtures),
            patch("nfl_value.confirmation_study.trial") as calculate,
            tempfile.TemporaryDirectory() as folder,
        ):
            output = SnapshotStore(folder)
            rid, m, _ = build(output, p, "a" * 40, kernel_hash())
            calculate.assert_not_called()
            self.assertFalse(m["screen_passed"])
            cases = list(validated_cases(output, rid))
            self.assertEqual(sum(c["decision"]["requested"] for c in cases), 6)
            self.assertTrue(all(c["decision"]["unattempted"] == 3 for c in cases))
            with patch("nfl_value.coarse_control_study.archive_inputs") as access:
                with self.assertRaisesRegex(ValueError, "frozen design"):
                    archive(output, rid)
                access.assert_not_called()
            with self.assertRaisesRegex(ValueError, "source differs"):
                build(output, p, "a" * 40, "0" * 64)

    def test_coverage_intervals_use_the_requested_denominator(self):
        with patch.object(sys, "path", [str(Path("scripts").resolve()), *sys.path]):
            summary = runpy.run_path("scripts/analyze_confirmation.py")["coverage_intervals"]
        good = dict(status="complete", simultaneous_covered=True, marginal_covered=[True] * 7)
        records = [deepcopy(good) for _ in range(8)] + [
            dict(status="failed"),
            dict(status="unattempted"),
        ]
        r = summary(records)
        self.assertEqual(r["joint"]["successes"], 8)
        self.assertEqual(r["joint"]["requested"], 10)
        self.assertEqual(r["joint"]["fraction"], 0.8)
        self.assertFalse(r["all_trials_attempted"])
        self.assertTrue(summary(records[:-1])["all_trials_attempted"])
        self.assertAlmostEqual(r["joint"]["low"], 0.4439045376923585, places=10)
        self.assertAlmostEqual(r["joint"]["high"], 0.9747892736731666, places=10)
        self.assertTrue(all(x == r["joint"] for x in r["marginal"]))
        with self.assertRaises(ValueError):
            summary([])


if __name__ == "__main__":
    unittest.main()
