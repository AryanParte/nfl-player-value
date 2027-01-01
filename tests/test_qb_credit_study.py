"""Known answers for signed QB contrasts and matched Gaussian error decomposition."""

from fractions import Fraction
import unittest
from unittest.mock import patch

import numpy as np

from scripts import qb_credit_inputs as inputs
from scripts import qb_credit_math as credit
from scripts import qb_credit_study as study
from scripts import qb_team_signal as signal
from test_qb_math import plan


def fixture():
    counts = {("a", "X", "g1"): 2, ("b", "X", "g2"): 3, ("c", "Y", "g1"): 5, ("c", "Y", "g2"): 1}
    listing = {"a": Fraction(1, 4), "b": Fraction(1, 4), "c": Fraction(1, 2)}
    sides = [(t, g) for t in ("X", "Y") for g in ("g1", "g2")]
    return counts, listing, sides


def population():
    return credit.Population.build(*inputs.layout(*fixture()))


class CreditDesignTests(unittest.TestCase):
    def test_incomplete_inventory_and_missing_mass_fail_closed(self):
        counts, listing, sides = fixture()
        for args in (
            (counts, {"a": Fraction(1, 3)}, sides),
            (counts, {"absent": Fraction(1)}, sides),
            (counts, listing, sides[1:]),
            (counts, listing, sides + sides[:1]),
            (dict(list(counts.items())[1:]), listing, sides),
            ({**counts, ("d", "X", "g1"): 0}, listing, sides),
        ):
            with self.assertRaises(ValueError):
                inputs.layout(*args)

    def test_cumulative_answers_and_opponent_pairing(self):
        pop = population()
        np.testing.assert_array_equal(pop.index["defense"], 1 - pop.index["offense"])
        totals = credit.totals(pop, np.array([-2.0, 1.0, 2.0]))
        np.testing.assert_allclose(totals["first_unit"], [-5.5, 0.75, 7.5])
        np.testing.assert_allclose(totals["equal_player"], [-14 / 3, 2, 10])
        np.testing.assert_allclose(totals["opportunity_weighted"], [-6, 0, 6], atol=1e-12)
        self.assertEqual(pop.design("joint").fixed_count, 1)
        self.assertEqual(pop.design("free_offense").fixed_count, 2)

    def test_connected_team_stress_disappears_when_only_one_common_shift_survives(self):
        counts, listing, sides = fixture()
        cells, w = inputs.layout(counts, listing, sides)
        stress = credit.indistinguishable(credit.Population.build(cells, w), cells, 1)
        # Half the benchmark mass on each component, independent unit-variance signals.
        value = stress["benchmarks"]["first_unit"]
        self.assertEqual(stress["components"], 2)
        self.assertAlmostEqual(value["worst_world_lower_bound_ep"], np.sqrt(49 / 6) / 2)
        counts["b", "Y", "g1"] = 1
        cells, w = inputs.layout(counts, listing, sides)
        connected = credit.indistinguishable(credit.Population.build(cells, w), cells, 1)
        self.assertEqual(connected["components"], 1)
        for result in connected["benchmarks"].values():
            self.assertAlmostEqual(result["distance_ep"], 0)

    def test_exact_risk_matches_direct_observation_space_gls(self):
        pop = population()
        cfg = plan()
        scales = cfg["simulation_effect_sd"]
        noise = cfg["simulation_noise_sd"]
        z = {g: np.eye(len(pop.names[g]))[idx] for g, idx in pop.index.items()}
        for arm in credit.ARMS:
            d = pop.design(arm)
            report = credit.known_risk(pop, d, cfg)
            n = len(d.x)
            f = np.ones((n, 1)) if arm == "joint" else z["offense"]
            v = noise**2 * np.eye(n) + sum(scales[g] ** 2 * z[g] @ z[g].T for g in d.groups)
            inv = np.linalg.inv(v)
            proj = inv - inv @ f @ np.linalg.inv(f.T @ inv @ f) @ f.T @ inv
            smoother = scales["qb"] ** 2 * z["qb"].T @ proj
            for name, c in pop.contrasts.items():
                target = report[name]["components_mse"]
                for g in credit.GROUPS:
                    effect = c @ smoother @ z[g]
                    if g == "qb":
                        effect -= c
                    mse = scales[g] ** 2 * np.sum(effect**2) / len(c)
                    self.assertAlmostEqual(target[g], mse, places=11)
                self.assertAlmostEqual(
                    target["play_noise"], noise**2 * np.sum((c @ smoother) ** 2) / len(c), places=11
                )
                if arm == "free_offense":
                    self.assertAlmostEqual(target["offense"], 0, places=11)


class TeamSignalTests(unittest.TestCase):
    def test_team_mix_uses_only_own_observed_players_and_exact_workload(self):
        pop = population()
        np.testing.assert_allclose(signal.composition(pop), [[0.4, 0.6, 0.0], [0, 0, 1]])
        d = pop.design("joint")
        reference = credit.known_risk(pop, d, plan())
        audit = signal.analyze(pop, plan(), reference)
        for cell in audit.values():
            self.assertLess(cell["clean_change_mse"], 0)
            self.assertAlmostEqual(cell["independent"]["mean_coverage"], 0.95)
        reference["first_unit"]["portable_rmse"] += 0.01
        with self.assertRaisesRegex(ValueError, "reconcile"):
            signal.analyze(pop, plan(), reference)

    def test_measurement_error_covariance_against_augmented_observation_solve(self):
        pop = population()
        d = pop.design("joint")
        cfg = plan()
        sd = cfg["simulation_effect_sd"]
        noise = cfg["simulation_noise_sd"]
        tau = sd["offense"]
        mix = signal.composition(pop)
        verified = signal.augmented_errors(d, sd, noise, tau, mix)
        q, o = d.group_indices[:2]
        m = len(o)
        rows = np.eye(len(d.names))[o]
        x = np.vstack([d.x, rows])
        f, z = x[:, :1], x[:, 1:]
        g = np.diag([sd[k.split("/")[0]] ** 2 for k in d.names[1:]])
        errors = np.diag([noise**2] * len(d.x) + [tau**2] * m)
        vi = np.linalg.inv(z @ g @ z.T + errors)
        residual = vi - vi @ f @ np.linalg.inv(f.T @ vi @ f) @ f.T @ vi
        # The same estimator gets either accurate or contaminated measurements.
        mapping = (g @ z.T @ residual)[q - 1]
        for dirty in (0, 1):
            actual = z.copy()
            actual[-m:, q - 1] += dirty * mix
            change = mapping @ actual - np.eye(len(g))[q - 1]
            expected = change @ g @ change.T + mapping @ errors @ mapping.T
            np.testing.assert_allclose(verified[dirty], expected, atol=1e-11, rtol=0)


class TrialTests(unittest.TestCase):
    def test_draws_are_paired_and_reproducible_with_new_randomness(self):
        pop = population()
        draw = study.draw(pop, plan(), 0)
        null, z = draw["team_only"]
        y, q = draw["portable"]
        np.testing.assert_array_equal(z, np.zeros(3))
        np.testing.assert_allclose(y - null, q[pop.index["qb"]])
        np.testing.assert_array_equal(study.draw(pop, plan(), 0)["portable"][0], y)
        self.assertFalse(np.array_equal(study.draw(pop, plan(), 1)["portable"][0], y))
        with self.assertRaises(ValueError):
            study.draw(pop, plan(), study.TRIALS)

    def test_known_penalties_free_offense_cancel_team_response(self):
        pop = population()
        d = pop.design("free_offense")
        y, _ = study.draw(pop, plan(), 3)["portable"]
        from nfl_value.qb_math import fit

        with patch.object(
            study.qb_math, "fit", side_effect=lambda d, y, cfg: fit(d, y, cfg, fixed=True)
        ):
            a, wa, _ = study.estimate(pop, d, plan(), y)
            b, wb, _ = study.estimate(
                pop, d, plan(), y + np.array([3.0, -4.0])[pop.index["offense"]]
            )
        for name in a:
            np.testing.assert_allclose(a[name], b[name], atol=1e-10)
            np.testing.assert_allclose(wa[name], wb[name], atol=1e-10)

    def test_interval_retains_covariance_and_cancels_common_qb_shift(self):
        pop = population()
        design = pop.design("joint")
        inds = design.group_indices[0]
        model = dict(coefficients=np.zeros(len(design.names)), boundary_groups=[])
        # A shared QB offset contributes nothing to any rate contrast.
        for common in (0, 5):
            cov = np.eye(len(design.names))
            cov[np.ix_(inds, inds)] += common
            with patch.object(study.qb_math, "fit", return_value=(model, cov)):
                _, half, _ = study.estimate(pop, design, plan(), np.ones(11))
            # QB a has two plays and weights 1/4, 1/4, 1/2.
            self.assertAlmostEqual(half["first_unit"][0], study.Z95 * np.sqrt(3.5))

    def test_failed_draws_are_misses_and_block_comparisons(self):
        pop = population()
        with patch.object(study, "estimate", side_effect=ValueError("singular")):
            _, out = study.experiment(pop, plan(), 2)
        self.assertFalse(study.promising(out))
        for result in out.values():
            self.assertEqual([r["trial"] for r in result["failures"]["joint"]], [0, 1])
            summary = result["benchmarks"]["first_unit"]
            self.assertIsNone(summary["free_minus_joint"])
            self.assertIsNone(summary["arms"]["joint"]["successful_fit_rmse_ep"])
            self.assertEqual(summary["arms"]["joint"]["coverage"], 0)
        info, loss = study.summarize({1: ({"m": np.zeros(3)}, {"m": np.ones(3)})}, "m", 2)
        self.assertEqual(info["coverage"], 0.5)
        self.assertEqual(info["coverage_mcse"], 0.5)
        self.assertIsNone(loss)

    def test_paired_simulation_decision(self):
        baseline = np.zeros(3)
        for sample, direction in (
            ([0, 0, 0], "tie"),
            ([2, 2, 2], "higher"),
            ([-1, -1, -1], "lower"),
            ([1, 2, -1], "unresolved"),
        ):
            self.assertEqual(study.compare(np.array(sample), baseline)["direction"], direction)

        def item(direction):
            return dict(
                benchmarks={
                    "first_unit": dict(
                        free_minus_joint=dict(direction=direction),
                        against_zero=dict(free_offense=dict(direction="lower")),
                    )
                }
            )

        self.assertTrue(study.promising(dict(team_only=item("lower"), portable=item("lower"))))
        self.assertFalse(study.promising(dict(team_only=item("lower"), portable=item("higher"))))
