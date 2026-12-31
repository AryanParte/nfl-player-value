"""Offline, synthetic answers for the frozen QB transfer diagnostic."""

from copy import deepcopy
from math import sqrt
import unittest
from unittest.mock import patch

from nfl_value import qb_math
from scripts import qb_mover_influence as influence
from scripts import qb_mover_study as study
from test_qb_math import plan, rows


def observation(qb, dest, game, y, team, without, qb_effect):
    keys = dict(game_id=game, play_id=1, qb=qb, offense_team=dest)
    control = dict(keys, observed_epa=y, predicted_epa=team)
    joint = dict(
        keys,
        observed_epa=y,
        predicted_epa=without + qb_effect,
        components=dict(context=0.5, offense=without - 0.25, defense=-0.25, game=0, qb=qb_effect),
    )
    return dict(keys, offense_epa=y), control, joint


class StudyTests(unittest.TestCase):
    def test_signed_outcomes_and_reestimated_non_qb_terms(self):
        args = observation("a", "A", "g", -3, 0, -1, -1)
        r = study.paired(*args)
        self.assertEqual(r.error_squared, dict(team=9, joint=1, without_qb=4))
        self.assertEqual(
            study.qb_expansion([r]),
            dict(mean_squared_qb_shift=1, twice_mean_shift_times_residual=4),
        )
        for key in ("game_id", "play_id", "qb", "offense_team", "observed_epa"):
            with self.assertRaisesRegex(ValueError, "unpaired"):
                study.paired(args[0], dict(args[1], **{key: "other"}), args[2])
        for value in (0.001, float("nan")):
            args[2]["components"]["game"] = value
            with self.assertRaisesRegex(ValueError, "reconcile"):
                study.paired(*args)

    def test_pooled_gain_can_mask_lower_equal_player_accuracy(self):
        high = study.paired(*observation("a", "A", "g1", 2, 0, 0, 2))
        low = study.paired(*observation("b", "B", "g2", 0, 0, 0, -3))
        result = study.summary([high] * 3 + [low])
        self.assertEqual(result["equal_qb_rmse"]["joint"], sqrt(4.5))
        self.assertEqual(result["pooled_rmse"]["joint"], 1.5)
        self.assertEqual(result["equal_qb_mse_delta"]["joint_minus_team"], 2.5)
        self.assertLess(result["pooled_rmse"]["joint"], result["pooled_rmse"]["team"])
        self.assertEqual(result["joint_vs"]["team"], dict(lower=1, tied=0, higher=1))
        self.assertIsNone(study.summary([]))

    def test_deletion_reweights_surviving_qbs_and_counts_empty_blocks(self):
        sample = [
            study.paired(*observation("a", "A", "g1", 4, 0, 0, 4)),
            study.paired(*observation("a", "A", "g2", 0, 0, 0, 2)),
            study.paired(*observation("b", "B", "g3", 1, 0, 0, 1)),
        ]
        result = study.sensitivity(sample, {"a": "a", "b": "a"})
        self.assertFalse(result["stable_descriptive_gain"])
        omitted = result["delete_one"]
        self.assertEqual(omitted["block"]["empty"], 1)
        self.assertIsNone(omitted["block"]["joint_minus_team"])
        self.assertEqual(omitted["game"]["joint_minus_team"]["maximum"], 1.5)
        self.assertEqual(omitted["game"]["joint_minus_team"]["minimum"], -8.5)
        self.assertEqual(omitted["qb"]["joint_minus_team"]["after_largest_exposure"], [-1])
        self.assertEqual(omitted["destination"], omitted["qb"])

    def test_both_comparators_and_every_nonempty_deletion_must_improve(self):
        labels = {"a": "a", "b": "b"}
        a = study.paired(*observation("a", "A", "g1", 2, 0, 0, 2))
        b = study.paired(*observation("b", "B", "g2", 1, 0, 0, 1))
        self.assertTrue(study.sensitivity([a, b], labels)["stable_descriptive_gain"])
        self.assertFalse(study.sensitivity([a, b], {"a": "a", "b": "a"})["stable_descriptive_gain"])
        tie = study.paired(*observation("b", "B", "g2", 1, 0, 1, 0))
        self.assertFalse(study.sensitivity([a, tie], labels)["stable_descriptive_gain"])
        self.assertEqual(study.summary([tie])["joint_vs"]["without_qb"]["tied"], 1)

    def test_forecast_uses_training_coefficients_only_and_checks_vocabulary(self):
        train = rows()
        test = [dict(r, game_id="future") for r in deepcopy(train[:2])]
        test[1]["qb"] = "cold"
        predictions, info = study.forecast(train, test, "joint", plan(), {1})
        self.assertEqual(info["unseen"], dict(qb=1, game=2))
        self.assertEqual(predictions[1]["components"]["qb"], 0)
        test[0]["offense_epa"] += 50
        again, meta = study.forecast(train, test, "joint", plan(), {1})
        self.assertEqual(info["model_sha256"], meta["model_sha256"])
        self.assertEqual(predictions[0]["predicted_epa"], again[0]["predicted_epa"])
        self.assertNotEqual(info["predictions_sha256"], meta["predictions_sha256"])
        for change in (
            dict(game_id=train[0]["game_id"]),
            dict(offense_team="other"),
            dict(qb="other"),
        ):
            with self.assertRaisesRegex(ValueError, "vocabulary"):
                study.forecast(train, [dict(test[0], **change)], "joint", plan(), set())

    def test_direct_joint_prediction_and_ablation_by_hand(self):
        r = rows()[0]
        model = dict(
            features=[
                "offense/" + r["offense_team"],
                "qb/" + r["qb"],
                "defense/" + r["defense_team"],
            ],
            groups=["qb", "offense", "defense", "game"],
            coefficients=[-0.75, 2.0, -0.5],
        )
        out, _ = qb_math.predict(model, [dict(r, offense_epa=-1)])
        self.assertEqual(out[0]["predicted_epa"], 0.75)
        result = study.paired(dict(r, offense_epa=-1), dict(out[0], predicted_epa=0), out[0])
        self.assertEqual(result.error_squared, dict(joint=1.75**2, without_qb=0.25**2, team=1))

    def test_sparse_reversal_masks_and_signed_weighting_gap(self):
        rare = study.paired(*observation("a", "A", "g1", 3, 0, 0, 3))
        common = study.paired(*observation("b", "B", "g2", 0, 0, 0, 2))
        sample = [rare] + [common] * 4
        labels = {"a": "a", "b": "a"}
        report = dict(strata=dict(mover=study.summary(sample)), **study.sensitivity(sample, labels))
        info = influence.trace(sample, labels, {"a": 12, "b": 8}, report)
        self.assertEqual(
            info["common"], dict(plays=1, qbs=1, games=1, destinations=1, workloads=[[12, 1]])
        )
        self.assertEqual(info["reversals"]["qb"]["shared"], 1)
        self.assertEqual(info["reversals"]["block"]["empty"], 1)
        for k in study.PRIMARY:
            self.assertAlmostEqual(info["weighting_gap"]["intersection_qbs"][k], -2.7)
            self.assertAlmostEqual(info["weighting_gap"]["others"][k], -1.2)
        report["delete_one"]["game"]["joint_minus_team"]["maximum"] += 0.02
        with self.assertRaisesRegex(ValueError, "reconcile"):
            influence.trace(sample, labels, {"a": 12, "b": 8}, report)

    def test_no_reversals_do_not_create_a_spurious_common_set(self):
        sample = [study.paired(*observation(q, q, q, 1, 0, 0, 1)) for q in ("a", "b")]
        labels = {"a": "a", "b": "b"}
        report = dict(strata=dict(mover=study.summary(sample)), **study.sensitivity(sample, labels))
        info = influence.trace(sample, labels, {"a": 3, "b": 6}, report)
        self.assertEqual(info["common"]["plays"], 0)

    def test_changed_counts_stop_before_fit(self):
        with (
            patch.object(study.data, "run", return_value=({}, {})),
            patch.object(qb_math, "fit") as fit,
        ):
            with self.assertRaisesRegex(ValueError, "cohorts differ"):
                study.run()
            fit.assert_not_called()
