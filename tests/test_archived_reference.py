"""Archived transfer protects source gates, the full family and every failure."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from scipy.sparse import csr_matrix
from scipy.stats import t

from scripts import archived_reference as archive
from nfl_value.component_allocation import integrate_allocated
from nfl_value.continuous_math import Target, normal_logpdf
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_proposal import WorkLimit
from nfl_value.powered_reference import EvidenceStore
from nfl_value.protective_mixture import restore_protective_mixture
from nfl_value.reference_pilot import CASES
from nfl_value.replicated_reference import conditional_integrand, summarize_integrals
from nfl_value.tail_controls import tail_proposal
from test_confirmation_study import fixture


def plan():
    return json.loads(Path("config/archived-powered-reference-v3.json").read_text())


class AnalyticTarget:
    """Constant Student-t contrast law under a four-dimensional Gaussian density."""

    def __init__(self, *_args, **_kwargs):
        self.evaluations = 0

    def conditional(self, point, contrasts):
        self.evaluations += 1
        return dict(
            diagonal=np.ones(len(contrasts)),
            posterior_scale=np.array([10.0]),
            posterior_shape=10.0,
            location=np.array([[-2.0], [1.0]]),
            log_likelihood=np.array([0.0]),
        )

    def prior(self, point, shift=0.0):
        # Deliberately different unnormalized masses: the numerical ratios must
        # cancel each block's own mass, not the primary mass. Synthetic only.
        return np.atleast_1d(normal_logpdf(np.atleast_2d(point), np.zeros(4), np.eye(4))) + shift

    def log_target(self, point):
        self.evaluations += 1
        return self.prior(point)[0]


def toy():
    candidate, _ = fixture()
    p = archive.execution_plan(candidate, plan(), 2, [0, 1])
    location = np.array([-2.0, 1.0])
    summaries = {
        s: dict(
            mean=location,
            sd=np.ones(2),
            low=location + t.ppf(0.025, 20),
            high=location + t.ppf(0.975, 20),
        )
        for s in [0.0, -0.7, 0.7]
    }
    initial = tail_proposal()
    identity = dict(
        name="real_evolving",
        contrasts=2,
        contrast_labels=["first_unit/a", "first_unit/b"],
        anchors=dict(indices=[0, 1], identities=["a", "b"]),
        shifts=list(summaries),
        response_sha256="a" * 64,
        initial_sampling_sha256=archive.sampling_hash(initial),
        entropy=[2026120201, 0, 0, 0],
        primary_qmc_valid=True,
        execution_plan_sha256=sha256(json_bytes(p)),
    )
    prepared = (None, None, np.eye(2), "evolving", summaries, initial, p, identity)
    bundle = ({"parent": {"plan": {}}}, {"plan": {}}, None, None, None, None)
    return p, prepared, bundle


class ArchivedReferenceTests(unittest.TestCase):
    def test_interrupted_attempt_never_becomes_numerical_evidence(self):
        p = plan()
        archive.verify_interrupted_predecessor(p)
        receipt = json.loads(Path(p["interrupted_predecessor"]["receipt"]).read_bytes())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "receipt.json"
            for key, value in (("completed_case_records", 5), ("ranking_ready", True)):
                changed = {**receipt, key: value}
                path.write_bytes(json_bytes(changed))
                wrong = deepcopy(p)
                wrong["interrupted_predecessor"].update(
                    receipt=str(path), receipt_sha256=sha256(path.read_bytes())
                )
                with (
                    self.subTest(key=key),
                    self.assertRaisesRegex(ValueError, "completed evidence"),
                ):
                    archive.verify_interrupted_predecessor(wrong)

    def test_failed_predecessor_closure_requires_exact_replay_and_unchanged_bytes(self):
        p = plan()
        receipt = json.loads(Path(p["predecessor"]["receipt"]).read_bytes())
        with tempfile.TemporaryDirectory() as folder:
            output = EvidenceStore(Path(folder) / "evidence")
            for name, record in receipt["cases"].items():
                self.assertEqual(
                    output.put(json_bytes(record)), receipt["manifest"]["objects"][name]
                )
            self.assertEqual(
                output.put(json_bytes(receipt["manifest"]), manifest=True), receipt["report_id"]
            )
            p["predecessor"]["store"] = str(output.root)
            archive.verify_failed_predecessor(p)
            corrupted = deepcopy(receipt)
            corrupted["replay"]["exact_reconstruction"] = False
            path = Path(folder) / "receipt.json"
            path.write_bytes(json_bytes(corrupted))
            wrong = deepcopy(p)
            wrong["predecessor"].update(receipt=str(path), receipt_sha256=sha256(path.read_bytes()))
            with self.assertRaisesRegex(ValueError, "exact replay"):
                archive.verify_failed_predecessor(wrong)
            digest = receipt["manifest"]["objects"][CASES[0]]
            output._path(digest).write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                archive.verify_failed_predecessor(p)

    def test_frozen_sources_and_receipt_fail_before_nfl_access(self):
        p = plan()
        archive.require_plan(p)
        with tempfile.TemporaryDirectory() as folder, patch.object(archive, "load_archive") as nfl:
            output = EvidenceStore(folder)
            for key, value in [
                ("workers", 3),
                ("base_seed", 1),
                ("ranking_ready", True),
                ("cases", CASES[:-1]),
                ("maximum_target_evaluations", 200000),
            ]:
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "frozen"):
                    archive.build(output, {**p, key: value}, "a" * 40)
            with patch.object(archive, "kernel_hash", return_value="0" * 64):
                with self.assertRaisesRegex(ValueError, "package has changed"):
                    archive.build(output, p, "a" * 40)
            real_read = Path.read_bytes

            def read(path):
                return b"corrupt" if str(path) == p["known_receipt"] else real_read(path)

            with patch.object(Path, "read_bytes", read):
                with self.assertRaisesRegex(ValueError, "receipt differs"):
                    archive.build(output, p, "a" * 40)
            nfl.assert_not_called()

    def test_anchors_respect_benchmark_order_and_ignore_qualification(self):
        context = dict(
            values=[
                dict(player_id=x, opportunities=n, eligible=e)
                for x, n, e in [
                    ("z", 20, True),
                    ("b", 50, False),
                    ("a", 50, False),
                    ("backup", 100, True),
                ]
            ],
            parent={"season": {"benchmark_weights": {"first_unit": {"a": 0.5, "b": 0.5}}}},
        )
        matrices = {"equal_player": None, "first_unit": None, "opportunity_weighted": None}
        expected = dict(indices=[6, 5], identities=["a", "b"])
        self.assertEqual(archive.anchors(context, None, "real_evolving", matrices), expected)
        changed = deepcopy(context)
        for v in changed["values"]:
            v.update(eligible=not v["eligible"], cavAA=-9999, epa=1000)
        self.assertEqual(archive.anchors(changed, None, "real_evolving", matrices), expected)
        self.assertEqual(
            archive.anchors(context, None, "continuous_prior_0", matrices)["indices"], [2, 1]
        )
        prepared = SimpleNamespace(
            names=["offense/2025/A", "offense/2026/B", "offense/2026/A", "defense/2026/C"],
            x=csr_matrix([[1, 1, 1, 1], [1, 1, 1, 0], [1, 0, 0, 0]]),
        )
        self.assertEqual(archive.anchors({}, prepared, "real_team", {})["indices"], [2, 3])

    def test_execution_view_preserves_procedure_and_all_primary_functionals(self):
        candidate, _ = archive.require_plan(plan())
        original = deepcopy(candidate)
        p = archive.execution_plan(candidate, plan(), 171, [57, 58])
        self.assertEqual(candidate, original)
        changed = {k for k in p if p[k] != candidate.get(k)}
        self.assertEqual(
            changed,
            {
                "base_seed",
                "maximum_seconds_per_trial",
                "endpoint_control",
                "allocation_ratio_columns",
                "allocation_tolerances",
            },
        )
        self.assertEqual(p["allocation_ratio_columns"], list(range(1, 514)))
        self.assertEqual(p["maximum_target_evaluations"], 160000)
        self.assertEqual(p["endpoint_control"]["columns"], [229, 230, 400, 401])
        self.assertEqual(p["allocation_tolerances"], [0.01] * 171 + [0.001] * 342)
        for n, anchors in [(1, [0, 1]), (3, [0, 0]), (3, [0, 3]), (3, [True, 2])]:
            with self.assertRaises(ValueError):
                archive.execution_plan(candidate, plan(), n, anchors)

    def test_separate_normalizers_signed_means_and_full_confidence_family(self):
        p, prepared, _ = toy()
        summaries, sampling = prepared[4:6]
        target = AnalyticTarget()
        points = np.array([[0.0] * 4, [0.2] * 4])
        logq = target.prior(points)
        raw = np.array(conditional_integrand(target, np.eye(2), summaries, 0)(points, logq))
        expected = np.array([1, 0, 0, 0.025, 0.025, 0.975, 0.975])
        for k, shift in enumerate(summaries):
            np.testing.assert_allclose(
                raw[:, 7 * k : 7 * (k + 1)], np.tile(expected * np.exp(shift), (2, 1)), atol=1e-13
            )
        # Include nonzero signed mean errors and variable masses with exact ratios.
        x = np.tile(np.r_[1, -0.004, 0.003, 0.025, 0.025, 0.975, 0.975], (8, 3))
        for k, shift in enumerate(summaries):
            x[:, 7 * k : 7 * (k + 1)] *= np.exp(shift) * (1 + np.arange(8)[:, None] / 100)
        out = summarize_integrals(x, summaries, p, sampling, "stabilized-mixture")
        self.assertTrue(out["valid"])
        self.assertAlmostEqual(out["simultaneous_critical"], t.isf(0.05 / (2 * 21), 7))
        self.assertGreater(out["simultaneous_critical"], t.isf(0.05 / (2 * 7), 7))
        for k in range(3):
            self.assertAlmostEqual(out["bounds"]["estimate"][7 * k + 1], -0.004)
            self.assertAlmostEqual(out["bounds"]["estimate"][7 * k + 2], 0.003)
        self.assertEqual(summaries[0.0]["mean"].tolist(), [-2, 1])

    def test_actual_engine_transfer_replays_and_rejects_component_corruption(self):
        p, prepared, bundle = toy()
        with (
            patch.object(archive, "prepare", return_value=prepared),
            patch.object(archive, "SquareRootTarget", AnalyticTarget),
        ):
            record, _ = archive.run_case(plan(), bundle, "real_evolving")
        self.assertEqual(record["status"], "complete", record.get("error"))
        self.assertTrue(record["numerical_valid"])
        initial, summaries = prepared[5], prepared[4]
        sampling = restore_protective_mixture(record["geometry"], initial, p)
        offset = (
            AnalyticTarget().log_target(sampling.mean)
            - sampling.logpdf(sampling.mean, "stabilized-mixture")[0]
        )
        f = conditional_integrand(AnalyticTarget(), np.eye(2), summaries, offset)
        independent = integrate_allocated(
            f,
            f,
            sampling,
            entropy=record["entropy"],
            fitting_entropy=record["entropy"],
            plan=p,
            adaptive=True,
            endpoint_settings=p["endpoint_control"],
        )
        for key in ("coarse", "correction", "plain_coarse"):
            np.testing.assert_array_equal(record[key], independent[key])
        self.assertEqual(record["work"]["total"], sum(record["target_evaluations"].values()))
        for kind in (
            "masses",
            "count",
            "entropy",
            "width",
            "decision",
            "shift_order",
            "scale",
            "raw",
        ):
            bad = deepcopy(record)
            if kind == "masses":
                bad["components"]["mixture_masses"][0] += 0.01
            elif kind == "count":
                bad["components"]["applied_counts"][0] *= 2
            elif kind == "entropy":
                bad["components"]["pilot_entropy"][-1] = 31
            elif kind == "width":
                bad["components"]["pilot_plain"][0][0].pop()
            elif kind == "decision":
                bad["numerical_valid"] = False
            elif kind == "shift_order":
                bad["shifts"].reverse()
            elif kind == "scale":
                bad["density_scale"]["point"][0] += 1
            else:
                bad["components"]["coarse_components"][0][0][1] += 1
            with self.subTest(kind=kind), self.assertRaises((ValueError, TypeError)):
                archive.validate_record(bad, initial, summaries, p, prepared[-1])

    def test_repaired_full_engine_handles_extreme_log_constants(self):
        p, prepared, bundle = toy()
        for constant in (-100000, 100000):

            class ShiftedTarget(AnalyticTarget):
                def prior(self, point, shift=0.0):
                    return super().prior(point, shift) + constant

            with (
                self.subTest(constant=constant),
                patch.object(archive, "prepare", return_value=prepared),
                patch.object(archive, "SquareRootTarget", ShiftedTarget),
            ):
                record, _ = archive.run_case(plan(), bundle, "real_evolving")
                self.assertEqual(record["status"], "complete", record.get("error"))
                self.assertTrue(record["numerical_valid"])
                self.assertEqual(record["work"]["counts"]["density_scale"], 1)
                self.assertEqual(
                    record["work"]["total"], sum(record["target_evaluations"].values())
                )
                self.assertFalse(record["ranking_ready"])

    def test_actual_log_target_cache_preserves_results_and_exact_accounting(self):
        class CachedTarget(AnalyticTarget):
            log_target = Target.log_target

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.cache = {}
                self.empty = np.zeros((0, 2))

        target = archive.TargetAccounting(CachedTarget())
        point = np.zeros(4)
        first = target.log_target(point)
        self.assertEqual(target.log_target(point), first)
        self.assertEqual(target.evaluations, 1)
        self.assertEqual(target.cache_hits, 1)
        target.conditional(point, np.eye(2))
        self.assertEqual(target.evaluations, 2)
        self.assertEqual(target.cache_hits, 1)
        with patch.object(target.target, "log_target", side_effect=ValueError("failed solve")):
            with self.assertRaisesRegex(ValueError, "failed solve"):
                target.log_target(point + 1)
        self.assertEqual(target.cache_hits, 1)
        with patch.object(target.target, "log_target", return_value=first):
            with self.assertRaisesRegex(ValueError, "solve count disagree"):
                target.log_target(point + 1)

        p, prepared, bundle = toy()
        with (
            patch.object(archive, "prepare", return_value=prepared),
            patch.object(archive, "SquareRootTarget", CachedTarget),
        ):
            record, _ = archive.run_case(plan(), bundle, "real_evolving")
        self.assertEqual(record["status"], "complete", record.get("error"))
        self.assertTrue(record["numerical_valid"])
        self.assertGreater(sum(record["log_target_cache_hits"].values()), 0)
        self.assertEqual(
            record["work"]["total"],
            sum(record["target_evaluations"].values())
            + sum(record["log_target_cache_hits"].values()),
        )
        with (
            patch.object(archive, "prepare", return_value=prepared),
            patch.object(archive, "SquareRootTarget", AnalyticTarget),
        ):
            uncached, _ = archive.run_case(plan(), bundle, "real_evolving")
        for key in ("coarse", "correction", "plain_coarse", "reference"):
            self.assertEqual(json_bytes(record[key]), json_bytes(uncached[key]), key)
        for value in (0, -1, True, record["work"]["total"]):
            wrong = deepcopy(record)
            wrong["log_target_cache_hits"]["coarse"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                archive.validate_record(wrong, prepared[5], prepared[4], p, prepared[-1])

    def test_exhaustion_retains_invalid_record_without_primary_repair(self):
        p, prepared, bundle = toy()
        with (
            patch.object(archive, "prepare", return_value=prepared),
            patch.object(archive, "SquareRootTarget", AnalyticTarget),
            patch.object(
                archive, "fit_protective_mixture", side_effect=WorkLimit("frozen budget exhausted")
            ),
        ):
            record, _ = archive.run_case(plan(), bundle, "real_evolving")
        self.assertEqual(record["status"], "failed")
        self.assertFalse(record["numerical_valid"])
        self.assertTrue(record["budget_exhausted"])
        self.assertFalse(record["ranking_ready"])
        corrupt = deepcopy(record)
        corrupt["numerical_valid"] = True
        with self.assertRaises(ValueError):
            archive.validate_record(corrupt, prepared[5], prepared[4], p, prepared[-1])

    def test_complete_case_denominator_and_exact_offline_inventory(self):
        p = plan()
        old = json.loads(Path(p["archive_parent_plan"]).read_text())
        parent = dict(plan={}, source_provenance={}, evidence_cutoff="frozen")
        primary = dict(objects={}, season=2026)
        bundle = (None, parent, None, primary, None, None)

        def run(_plan, _bundle, name, **_kwargs):
            return dict(
                name=name,
                status="failed" if name == CASES[1] else "complete",
                numerical_valid=name != CASES[1],
                ranking_ready=False,
            ), 0.1

        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(archive, "authorize", return_value={}),
            patch.object(archive, "load_archive", return_value=bundle),
            patch.object(archive, "run_case", side_effect=run) as case,
        ):
            output = EvidenceStore(folder)
            rid, m, _ = archive.build(output, p, "a" * 40, workers=1)
            self.assertEqual(case.call_count, 5)
            self.assertEqual(set(m["objects"]), set(CASES))
            self.assertFalse(m["archived_agreement_passed"])
            self.assertFalse(m["ranking_ready"])
            self.assertEqual(m["primary_report"], old["primary_pilot"])
            # Isolate manifest provenance checks; record arithmetic is exercised
            # above through the actual engine and corruption tests.
            with (
                patch.object(archive, "prepare", return_value=(None,) * 4 + ({}, None, {}, {})),
                patch.object(archive, "validate_record"),
            ):
                self.assertEqual(archive.read_result(output, rid), m)
                for key, value in [
                    ("primary_report", "0" * 64),
                    ("ranking_ready", True),
                    ("calibration_completed", True),
                    ("evidence_cutoff", "later"),
                    ("adapter_sha256", "0" * 64),
                    ("archived_agreement_passed", True),
                ]:
                    bad = deepcopy(m)
                    bad[key] = value
                    with patch.object(
                        output,
                        "read",
                        side_effect=lambda digest, manifest=False: (
                            json_bytes(bad) if manifest else EvidenceStore.read(output, digest)
                        ),
                    ):
                        with self.subTest(key=key), self.assertRaises(ValueError):
                            archive.read_result(output, rid)
                bad = deepcopy(m)
                bad["objects"].pop(CASES[-1])
                with patch.object(output, "read", return_value=json_bytes(bad)):
                    with self.assertRaisesRegex(ValueError, "complete cases"):
                        archive.read_result(output, rid)
            repeated, _, _ = archive.build(
                EvidenceStore(folder, compare=True), p, "a" * 40, workers=1
            )
            self.assertEqual(repeated, rid)
            object_path = Path(folder) / "objects" / m["objects"][CASES[0]]
            object_path.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                archive.build(EvidenceStore(folder, compare=True), p, "a" * 40, workers=1)


if __name__ == "__main__":
    unittest.main()
