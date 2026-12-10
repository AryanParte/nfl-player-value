"""Independent allocation algebra, nested-net accounting and immutable evidence."""

from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.stats import norm

from nfl_value.component_allocation import component_integrals
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from nfl_value.two_level_reference import sampling_hash
from scripts import allocation_study as study
from scripts.family_controls import fit_family
from scripts.family_targets import FamilyTarget, fixture as family_fixture
from scripts.full_family_allocation import (
    choose_counts,
    feasible_counts,
    family_pilot,
    integrate_prefixes,
)
from test_confirmation_study import fixture as small_policy
from test_control_capacity import ExhaustedPool as CapacityExhaustedPool
from test_endpoint_controls import AnalyticProposal
from test_family_controls import integrand


def plan():
    return json.loads(Path("config/family-allocation-v1.json").read_bytes())


class ExhaustedPool(CapacityExhaustedPool):
    def __init__(self, **_kwargs):
        self.p = plan()


class AllocationTests(unittest.TestCase):
    def test_diagnostics_keep_late_own_mass_and_signed_component_covariance(self):
        from scripts.analyze_family_allocation import losses, component_evidence

        z = np.arange(-3.5, 4.5)
        a = np.ones((8, 8))
        a[:, 4] = 2
        a[:, 5] = -4 + 0.1 * z
        row = dict(
            coarse={"family_max": a},
            correction=np.zeros_like(a),
            components=dict(
                family_allocation={"scores": np.ones((1, 6))}, allocations={"family_max": [8]}
            ),
        )
        result = losses(row, "family_max", 1, [1, 2])
        np.testing.assert_allclose(result["predicted"], 1 / 64)
        self.assertAlmostEqual(result["observed"][3], np.var(0.05 * z, ddof=1) / 8 / 0.01**2)
        self.assertEqual(result["observed"][0], 0)
        raw = np.ones((8, 2, 2))
        raw[:, 0, 1], raw[:, 1, 1] = z, -2 * z
        a = 0.75 * raw[:, 0] + 0.25 * raw[:, 1]
        row = dict(
            coarse={"family_max": a},
            correction=np.zeros_like(a),
            components=dict(
                coarse_components={"family_max": raw},
                mixture_masses=[0.75, 0.25],
                allocations={"family_max": [2, 6]},
            ),
        )
        result = component_evidence(row, "family_max", {"coordinate": 1, "denominator": 0})
        scale = np.var(z, ddof=1) / 8
        np.testing.assert_allclose(result["diagonal"], [0.5625 * scale, 0.25 * scale])
        self.assertAlmostEqual(result["cross_covariance"], -0.75 * scale)
        self.assertAlmostEqual(result["total"], 0.0625 * scale)

    def test_exact_objectives_against_independent_enumeration(self):
        feasible = [n for n in product((2, 4, 8, 16), repeat=3) if sum(n) == 16]
        self.assertEqual(feasible_counts(3, 16, 2), tuple(feasible))
        self.assertEqual(len(feasible_counts(8, 2048, 32)), 21085)
        for scores in (
            [[1, 2], [9, 1], [3, 8]],
            [[1, 1], [1, 1], [1, 1]],
            [[20, 0], [0, 8], [0, 8]],
        ):
            for objective in ("sum", "max"):

                def key(counts):
                    loss = [sum(scores[j][k] / counts[j] for j in range(3)) for k in range(2)]
                    return (
                        (sum(loss), counts)
                        if objective == "sum"
                        else (max(loss), sum(loss), counts)
                    )

                expected = min(feasible, key=key)
                result = choose_counts(scores, 16, 2, objective)
                self.assertEqual(result["counts"], list(expected))
                np.testing.assert_allclose(
                    result["predicted_coordinate_losses"],
                    np.sum(np.asarray(scores) / np.asarray(expected)[:, None], axis=0),
                )
        # Sum: 1.5+4=5.5 at (8,4,4); max: max(3,3)=3 at (4,4,8).
        scores = [[12, 0], [0, 8], [0, 8]]
        self.assertEqual(choose_counts(scores, 16, 2, "sum")["counts"], [8, 4, 4])
        self.assertEqual(choose_counts(scores, 16, 2, "max")["counts"], [4, 4, 8])
        self.assertNotEqual(
            choose_counts(scores, 16, 2, "sum")["counts"],
            choose_counts(scores, 16, 2, "max")["counts"],
        )
        for objective in ("sum", "max"):
            self.assertEqual(
                choose_counts(np.zeros((8, 3)), 2048, 32, objective)["counts"], [256] * 8
            )
        for scores, budget, minimum, objective in (
            ([[np.nan]], 8, 2, "sum"),
            ([[-1]], 8, 2, "max"),
            ([[1]] * 3, 4, 2, "max"),
            ([[1]], 7, 2, "sum"),
            ([[1]], 8, 2, "other"),
        ):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                choose_counts(scores, budget, minimum, objective)

    def test_own_normalizer_covariance_rescaling_and_wrong_endpoint_exclusion(self):
        p, _ = small_policy()
        p.update(nodes_per_replicate=16, allocation_component_nodes=4, allocation_minimum_nodes=2)
        rng = np.random.default_rng(6120602)
        plain = rng.normal(size=(8, 3, 15))
        plain[:, :, (0, 4, 8)] = rng.uniform(0.5, 2, size=(8, 3, 3))
        controlled = rng.normal(size=plain.shape)
        weights = np.array([0.25, 0.25, 0.5])
        answer = family_pilot(plain, controlled, weights, p, 1, 3)
        means = sum(weights[j] * plain[:, j, :].mean(axis=0) for j in range(3))
        expected = np.zeros((3, 9))
        for b in range(3):
            mass = means[4 * b]
            for k, tolerance in enumerate((0.01, 0.001, 0.001)):
                column = 4 * b + 1 + k
                anchor = means[column] / mass
                for j in range(3):
                    cov = np.cov(controlled[:, j, [column, 4 * b]], rowvar=False, ddof=1)
                    variance = cov[0, 0] + anchor**2 * cov[1, 1] - 2 * anchor * cov[0, 1]
                    expected[j, 3 * b + k] = (
                        weights[j] ** 2 * 4 * variance / (mass * tolerance) ** 2
                    )
        np.testing.assert_allclose(answer["scores"], expected, rtol=3e-15)
        scaled = [plain.copy(), controlled.copy()]
        for a in scaled:
            for b, factor in enumerate((0.25, 8, 2)):
                a[:, :, 4 * b : 4 * b + 4] *= factor
            a[:, :, 12:] *= -1000
        other = family_pilot(*scaled, weights, p, 1, 3)
        np.testing.assert_array_equal(other["scores"], answer["scores"])
        self.assertEqual(other["rules"], answer["rules"])
        for wrong in (np.zeros_like(plain), plain * np.nan):
            with self.assertRaises(ValueError):
                family_pilot(wrong, controlled, weights, p, 1, 3)
        with self.assertRaises(ValueError):
            family_pilot(plain, controlled, 1.0, p, 1, 3)

    def test_late_block_changes_allocation_even_with_identical_primary(self):
        p, _ = small_policy()
        p.update(nodes_per_replicate=16, allocation_minimum_nodes=2)
        plain = np.ones((8, 3, 8))
        controlled = plain.copy()
        controlled[:, 0, 1] += np.arange(8)
        first = family_pilot(plain, controlled, [1 / 3] * 3, p, 1, 2)
        controlled[:, 2, 5] += 100 * np.arange(8)
        second = family_pilot(plain, controlled, [1 / 3] * 3, p, 1, 2)
        for variant in first["rules"]:
            self.assertGreater(
                second["rules"][variant]["counts"][2], first["rules"][variant]["counts"][2]
            )

    def test_nested_prefixes_match_unchanged_integrator_and_unique_point_cost(self):
        p, _ = small_policy()
        q, calls = AnalyticProposal(), []
        fitted = fit_family(
            integrand,
            q,
            entropy=[6120603],
            plan=p,
            settings=plan(),
            contrasts=3,
            blocks=2,
            arm="full_family",
        )
        allocations = {"a": [64, 32], "b": [32, 64]}

        def f(x, logq):
            calls.append(len(x))
            return integrand(x, logq)

        result = integrate_prefixes(
            f, q, entropy=[6120604], replicates=8, allocations=allocations, fitted=fitted
        )
        self.assertEqual(sum(calls), 8 * 128)
        self.assertEqual(result["maximum_counts"], [64, 64])
        for arm, counts in allocations.items():
            reference = component_integrals(
                integrand, q, entropy=[6120604], replicates=8, counts=counts, fitted=fitted
            )
            for key in ("plain", "controlled", "plain_components", "controlled_components"):
                np.testing.assert_array_equal(result[key][arm], reference[key])
        with self.assertRaises(ValueError):
            integrate_prefixes(
                f,
                q,
                entropy=[6120604],
                replicates=8,
                allocations={"a": [64, 32], "b": [32, 32]},
                fitted=fitted,
            )
        # Independently known negative integral, mixture density and unequal count allocation.
        zero = SimpleNamespace(
            basis=SimpleNamespace(sampling_sha256=sampling_hash(q)),
            adjustment=lambda x, q: np.zeros((len(x), 1)),
        )

        def negative(x, logq):
            return ((-2 + x[:, 0]) * np.exp(norm.logpdf(x[:, 0], -1, 1.2) - logq))[:, None]

        r = integrate_prefixes(
            negative,
            q,
            entropy=[6120605],
            replicates=16,
            allocations={"a": [2048, 1024], "b": [1024, 2048]},
            fitted=zero,
        )
        for arm in ("a", "b"):
            self.assertAlmostEqual(r["plain"][arm].mean(), -3.0, delta=0.002)

    def test_frozen_identity_and_new_known_answers(self):
        p = plan()
        family, parent = study.require_plan(p)
        self.assertEqual(parent["maximum_target_evaluations"], 160000)
        self.assertEqual(p["candidate"], "family_max")
        with self.assertRaises(ValueError):
            study.require_plan({**p, "candidate": "family_sum"})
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

    def test_engine_retains_failures_and_detects_corrupted_work_or_evidence(self):
        p = plan()
        family, full = study.require_plan(p)
        parent, _ = small_policy()
        target, initial, truths, masses, f = family_fixture(16, family, full)
        args = (target, initial, truths, masses, f, p, parent, 16, 6120606)
        record, _ = study.trial(*args)
        self.assertEqual(record["status"], "complete", record.get("error"))
        validate = lambda r: study.validate_record(
            r, initial, truths, masses, p, parent, 16, 6120606
        )
        validate(record)
        for field in (
            "coarse",
            "work",
            "entropy",
            "normalizer",
            "counts",
            "assessment",
            "standalone",
        ):
            wrong = deepcopy(record)
            if field == "coarse":
                wrong["coarse"]["family_max"][0][0] += 0.1
            elif field == "work":
                wrong["work"]["counts"]["fine_evaluation"] += 1
                wrong["work"]["total"] += 1
            elif field == "entropy":
                wrong["components"]["pilot_entropy"] = record["entropy"]
            elif field == "normalizer":
                wrong["components"]["family_allocation"]["normalizers"][0] *= 2
            elif field == "counts":
                wrong["components"]["allocations"]["family_max"][0] *= 2
            elif field == "assessment":
                wrong["assessments"]["family_max"]["bounds"]["low"][0] -= 0.1
            else:
                wrong["standalone_target_evaluations_per_method"] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(wrong)
        with patch(
            "scripts.allocation_study.family_pilot", side_effect=ValueError("forced pilot failure")
        ):
            failed, _ = study.trial(*args)
        self.assertEqual(failed["failed_stage"], "pilot")
        self.assertIn("fit", failed)
        validate(failed)

    def test_incomplete_evidence_cannot_pass_and_replays_exactly(self):
        p = plan()
        with tempfile.TemporaryDirectory() as directory:
            store = EvidenceStore(Path(directory))
            with (
                patch("scripts.allocation_study.ProcessPoolExecutor", ExhaustedPool),
                patch(
                    "scripts.allocation_study.fixture",
                    return_value=(None, None, [{"mean": [0.0] * 8}] * 3, [1.0, 0.7, 1.4], None),
                ),
            ):
                digest, manifest, _ = study.build(store, p, "a" * 40)
                self.assertEqual(len(manifest["objects"]), 256)
                self.assertFalse(manifest["decision"]["progress_to_further_validation"])
                self.assertEqual(study.read_result(store, digest)[0], manifest)
                from scripts.analyze_family_allocation import analyze

                finding = analyze(store, digest)
                self.assertEqual(finding["decision_unchanged"], manifest["decision"])
                self.assertEqual(finding["independent_trials_added"], 0)
                self.assertEqual(
                    finding["findings"]["24"]["shared_construction_failures"], {"unattempted": 64}
                )
                replay, result, _ = study.build(
                    EvidenceStore(Path(directory), compare=True), p, "a" * 40
                )
                self.assertEqual((replay, result), (digest, manifest))
                wrong = deepcopy(manifest)
                wrong["decision"]["progress_to_further_validation"] = True
                bad_id = store.put(json_bytes(wrong), manifest=True)
                with self.assertRaisesRegex(ValueError, "decision"):
                    study.read_result(store, bad_id)
