"""Offline reduced trial checks separate from the eight study geometries."""

from copy import deepcopy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from scripts import paired_selection_study as study
import test_triangular_transport as fixture


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        settings, _, plan = study.plans()
        _, rules, cls.case = fixture.TriangularTransportTests().small()
        cls.rules = {**rules, "nodes_per_replicate": 512}
        cls.settings = {
            **settings,
            "targets": [18],
            "trials": 1,
            "selection_nodes": 16,
            "evaluation_nodes": 32,
        }
        cls.plan = {**plan, "diagnostic_nodes_per_component": 32}
        cls.args = cls.case, cls.settings, cls.plan, cls.rules, 18, 0
        cls.row = study.trial(*cls.args)
        if cls.row["status"] != "complete":
            raise AssertionError(cls.row["error"])

    def test_separate_draws_and_complete_charges(self):
        r = self.row
        seed = self.settings["base_seed"]
        for k, name in enumerate(study.paired.ARMS):
            self.assertNotIn("diagnostic", r["training"]["arms"][name])
            self.assertEqual(r["holdout"][name]["diagnostic"]["entropy"], [seed, 1, 18, 0, 97 + k])
        self.assertEqual(r["selection"]["entropy"], [seed, 4, 18, 0])
        self.assertEqual(r["integration"]["entropy"], [seed, 3, 18, 0])
        self.assertEqual(r["integration"]["selected"], r["choice"]["selected"])
        self.assertEqual(r["charges"]["selection"], 2 * 9 * 16)
        self.assertEqual(r["charges"]["selection_check"], 2 * 9 * 16)
        self.assertEqual(r["charges"]["holdout_check"], 18 * 32)
        self.assertEqual(sum(r["charges"].values()), r["calls"])
        self.assertEqual(r["calls"] - r["cost"]["standalone"], 2 * 18 * 32 + 2 * 9 * 16)

    def test_holdout_cannot_change_training_or_integrals(self):
        original = study.parent.fit.combined_diagnostic

        def change(*args):
            evidence = original(*args)
            for t in evidence["terms"]:
                for k in t:
                    t[k] = [0.0] * 99
            return evidence

        with patch.object(study.parent.fit, "combined_diagnostic", side_effect=change):
            altered = study.trial(*self.args)
        self.assertEqual(altered["status"], "complete")
        self.assertNotEqual(altered["holdout"], self.row["holdout"])
        for k in ("training", "selection", "integration", "assessment"):
            self.assertEqual(altered[k], self.row[k])

    def test_manifest_tampering_and_read_only_replay(self):
        args = self.settings, self.plan, self.rules, {18: self.case}, {}, "a" * 40
        with TemporaryDirectory() as directory, patch.object(study, "trial", return_value=self.row):
            output = EvidenceStore(directory)
            result = study.run(output, *args)
            saved = study.read(output, result["report_id"], self.settings, self.plan)
            replay = study.run(EvidenceStore(directory, compare=True), *args, saved=saved)
            self.assertEqual(result["report_id"], replay["report_id"])
            for values in (dict(ranking_ready=True), dict(calls=1), dict(source_sha256="0" * 64)):
                forged = output.put(json_bytes({**saved, **values}), manifest=True)
                with self.assertRaisesRegex(ValueError, "decision"):
                    study.read(output, forged, self.settings, self.plan)
            bad = deepcopy(self.row)
            bad["selection"]["weighted"]["candidate"][0][0] += 10
            blob, logical, size = study.parent.storage.encode(bad)
            entry = dict(sha256=output.put(blob), logical_sha256=logical, logical_bytes=size)
            altered = output.put(json_bytes({**saved, "objects": {"18/0": entry}}), manifest=True)
            with self.assertRaisesRegex(ValueError, "training evidence"):
                study.read(output, altered, self.settings, self.plan)

    def test_unattempted_fit_blocks_completion_and_stays_unattempted(self):
        plan = {**self.plan, "maximum_seconds_total": 0}
        args = self.settings, plan, self.rules, {}, {}, "b" * 40
        with (
            TemporaryDirectory() as directory,
            patch.object(study, "trial", side_effect=AssertionError("retry")),
        ):
            store = EvidenceStore(directory)
            result = study.run(store, *args)
            self.assertEqual(result["summaries"]["18"]["unattempted"], 1)
            self.assertEqual(result["decision"], "reject")
            saved = study.read(store, result["report_id"], self.settings, plan)
            replay = study.run(EvidenceStore(directory, compare=True), *args, saved=saved)
            self.assertEqual(result["report_id"], replay["report_id"])
