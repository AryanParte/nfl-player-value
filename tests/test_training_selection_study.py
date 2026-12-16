"""Offline study contracts on a reduced, separate synthetic target."""

from copy import deepcopy
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore
from scripts import training_selection_study as study
import test_triangular_transport as fixtures


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        settings, _, plan = study.plans()
        _, parent, cls.case = fixtures.TriangularTransportTests().small()
        cls.p = {**parent, "nodes_per_replicate": 512}
        cls.settings = {
            **settings,
            "targets": [18],
            "trials": 1,
            "selection_nodes": 16,
            "evaluation_nodes": 32,
        }
        cls.plan = {**plan, "diagnostic_nodes_per_component": 16}
        cls.row = study.trial(cls.case, cls.settings, cls.plan, cls.p, 18, 0)
        if cls.row["status"] != "complete":
            raise AssertionError(cls.row.get("error"))

    def test_selection_precedes_holdout_and_integration_and_keeps_charges(self):
        row = self.row
        self.assertEqual(row["cost"]["total"], sum(row["charges"].values()))
        self.assertEqual(
            row["cost"]["standalone"], row["charges"]["training"] + 2 * 16 * 8 + 512 * 8
        )
        self.assertEqual(row["charges"]["evaluation"], 18 * 32)
        self.assertEqual(row["charges"]["selection_check"], 18 * 16)
        self.assertEqual(row["charges"]["verification"], 18 * 32)
        seed = self.settings["base_seed"]
        for j, a in enumerate(("baseline", "candidate")):
            self.assertEqual(
                row["training"]["arms"][a]["diagnostic"]["entropy"], [seed, 1, 18, 0, 97 + j]
            )
            self.assertEqual(row["holdout"][a]["diagnostic"]["entropy"], [seed, 2, 18, 0, j])
        self.assertEqual(row["integration"]["entropy"], [seed, 3, 18, 0])
        self.assertEqual(row["integration"]["selected"], row["choice"]["selected"])
        # Perturb only independent diagnostic evidence. The chosen integration stays identical.
        original = study.held_out

        def altered(*args):
            arms = original(*args)
            arms["candidate"]["diagnostic"]["terms"] = [
                {k: [0.0] * 99 for k in term} for term in arms["candidate"]["diagnostic"]["terms"]
            ]
            return arms

        with patch.object(study, "held_out", side_effect=altered):
            other = study.trial(self.case, self.settings, self.plan, self.p, 18, 0)
        self.assertNotEqual(row["holdout"], other["holdout"])
        self.assertEqual(row["choice"], other["choice"])
        self.assertEqual(row["integration"], other["integration"])

    def test_reconstruct_weighted_components_and_reject_mixed_domains(self):
        r = self.row
        record = r["integration"]
        args = (r["training"], r["choice"]["selected"], record["entropy"], self.p)
        coarse, correction = study.reconstruct(record, *args)
        for values, key, arm in (
            (coarse, "coarse", record["selected"]),
            (correction, "correction", "baseline"),
        ):
            weights = r["training"]["arms"][arm]["mixture_masses"]
            np.testing.assert_allclose(
                values, np.einsum("ijk,j->ik", record[key], weights), rtol=1e-12, atol=1e-14
            )
        for key in ("counts", "correction_counts", "entropy", "correction", "coarse", "selected"):
            bad = deepcopy(record)
            if key == "selected":
                bad[key] = "other"
            else:
                bad[key].pop()
            with self.subTest(key=key), self.assertRaises(ValueError):
                study.reconstruct(bad, *args)

    def test_exact_physical_tie_never_counts_as_a_curved_gain(self):
        r = study.sketch(self.row)
        r.update(selected="baseline", precision=True, wrong_rejected=True)
        r["energies"] = dict(baseline=[1.0] * 99, candidate=[0.1] * 99)

        def summary():
            return study.summarize([r], self.settings, self.plan)["18"]

        self.assertEqual(summary()["selected_ratio"], 1.0)
        self.assertEqual(summary()["worse_choices"], 1)
        self.assertTrue(summary()["passed"])
        self.assertFalse(
            study.summarize([r], {**self.settings, "curved": [18]}, self.plan)["18"]["passed"]
        )
        r["precision"] = False
        self.assertFalse(summary()["passed"])
        r.update(precision=True, selected="candidate")
        r["energies"]["baseline"][0] = 0
        self.assertFalse(summary()["passed"])
        r.update(status="failed")
        self.assertFalse(summary()["passed"])
        with self.assertRaises(ValueError):
            study.summarize([r, r], self.settings, self.plan)

    def test_stopped_study_preserves_denominator_and_source_identity(self):
        args = (
            self.settings,
            {**self.plan, "maximum_stored_bytes": 10000},
            self.p,
            {18: self.case},
            {},
            "a" * 40,
        )
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(study, "trial", side_effect=AssertionError("no top-up")),
        ):
            store = EvidenceStore(directory)
            result = study.run(store, *args)
            self.assertEqual(result["decision"], "reject")
            self.assertEqual(result["summaries"]["18"]["unattempted"], 1)
            saved = study.read_manifest(store, result["report_id"], self.settings)
            replay = study.run(EvidenceStore(directory, compare=True), *args, saved=saved)
            self.assertEqual(replay["report_id"], result["report_id"])
            forged = store.put(json_bytes({**saved, "ranking_ready": True}), manifest=True)
            with self.assertRaises(ValueError):
                study.read_manifest(store, forged, self.settings)
