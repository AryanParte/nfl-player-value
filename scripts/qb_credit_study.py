"""Frozen offline stress test of cumulative QB credit. No NFL performance outcomes."""

from collections import Counter
import json
from pathlib import Path
import socket
import sys

import numpy as np
import scipy

from nfl_value import qb_math
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.qb_simulation import Z95
from scripts import pregame_pairs
from scripts import qb_credit_inputs as inputs
from scripts import qb_credit_math as credit

DESIGN = "88eed886b10fe87147246ee6d57f1721ab93672474ff8b333f86c4e20f9ffcc6"
SETTINGS = "308911003cb9faa21f2d347cb7526dde3faa3575efc8356138f063f8e0659cb8"
SOLVER = "41646fd632160990d179e86f2ee96d4c5b605c85028d96fa3a5b776008a29588"
SEED = 2027010101
TRIALS = 64


def draw(pop, plan, replicate):
    """Common random numbers pair the null and signal trials without changing noise."""
    if not 0 <= replicate < TRIALS:
        raise ValueError("outside frozen trial range")

    def normal(stream, scale, size):
        rng = np.random.Generator(np.random.PCG64([SEED, replicate, stream]))
        return rng.normal(0, scale, size)

    effects = {
        g: normal(i, plan["simulation_effect_sd"][g], len(pop.names[g]))
        for i, g in enumerate(credit.GROUPS)
    }
    rest = normal(4, plan["simulation_noise_sd"], len(pop.index["qb"]))
    for g in ("offense", "defense", "game"):
        rest += effects[g][pop.index[g]]
    q = effects["qb"]
    return dict(team_only=(rest, np.zeros_like(q)), portable=(rest + q[pop.index["qb"]], q))


def estimate(pop, design, plan, y):
    model, cov = qb_math.fit(design, y, plan)
    qi = design.group_indices[design.groups.index("qb")]
    beta = np.asarray(model["coefficients"])
    q = beta[qi]
    other = beta.copy()
    other[qi] = 0
    residual = y - design.x @ beta
    credit.agree(design.x @ other + q[pop.index["qb"]] + residual, y)
    values = credit.totals(pop, q)
    block = cov[np.ix_(qi, qi)]
    widths = {}
    for name, c in pop.contrasts.items():
        variance = np.diag(c @ block @ c.T)
        if not (np.isfinite(variance) & (variance > 0)).all():
            raise ValueError("invalid conditional contrast variance")
        widths[name] = Z95 * np.sqrt(variance)
    return values, widths, model["boundary_groups"]


def se(values):
    return float(np.std(values, ddof=1) / np.sqrt(len(values)))


def compare(left, right):
    if left is None or right is None:
        return None
    delta = left - right
    average, error = float(delta.mean()), se(delta)
    direction = "unresolved"
    if np.all(delta == 0):
        direction = "tie"
    elif abs(average) > 3 * error:
        direction = "lower" if average < 0 else "higher"
    return dict(mean_mse_difference=average, mcse=error, direction=direction)


def summarize(results, name, trials):
    """One loss and coverage fraction per independent synthetic season."""
    mse = []
    largest = []
    coverage = np.zeros(trials)
    for i, (errors, widths) in results.items():
        gap = errors[name]
        mse.append(np.mean(gap**2))
        largest.append(np.max(abs(gap)))
        coverage[i] = np.mean(abs(gap) <= widths[name])
    point, error = float(coverage.mean()), se(coverage)
    report = dict(
        successful_fits=len(mse),
        successful_fit_rmse_ep=float(np.sqrt(np.mean(mse))) if mse else None,
        mean_successful_fit_max_absolute_error_ep=float(np.mean(largest)) if largest else None,
        coverage=point,
        coverage_mcse=error,
        severe_undercoverage=point + 1.96 * error < 0.90,
    )
    report["trials_sha256"] = sha256(
        json_bytes(
            {
                str(i): dict(error_ep=e[name].tolist(), half_width_ep=h[name].tolist())
                for i, (e, h) in results.items()
            }
        )
    )
    return report, np.asarray(mse) if len(mse) == trials else None


def experiment(pop, plan, trials):
    if not 2 <= trials <= TRIALS:
        raise ValueError("invalid diagnostic replicate count")
    designs = {arm: pop.design(arm) for arm in credit.ARMS}
    risks = {arm: credit.known_risk(pop, d, plan) for arm, d in designs.items()}
    outcomes = {}
    for scenario in ("team_only", "portable"):
        fits = {a: {} for a in credit.ARMS}
        boundaries = {a: Counter() for a in credit.ARMS}
        failures = {a: [] for a in credit.ARMS}
        zero = {k: [] for k in pop.contrasts}
        for i in range(trials):
            y, q = draw(pop, plan, i)[scenario]
            truth = credit.totals(pop, q)
            for k, target in truth.items():
                zero[k].append(np.mean(target**2))
            for arm, d in designs.items():
                try:
                    values, widths, boundary = estimate(pop, d, plan, y)
                except (ValueError, np.linalg.LinAlgError, FloatingPointError) as err:
                    failures[arm].append(dict(trial=i, reason=str(err)))
                    continue
                boundaries[arm].update(boundary)
                errors = {k: values[k] - target for k, target in truth.items()}
                fits[arm][i] = errors, widths
        benchmarks = {}
        for name in pop.contrasts:
            baseline = np.asarray(zero[name])
            arms, losses = {}, {}
            for arm in credit.ARMS:
                arms[arm], losses[arm] = summarize(fits[arm], name, trials)
            benchmarks[name] = dict(
                arms=arms,
                zero_rmse_ep=float(np.sqrt(baseline.mean())),
                free_minus_joint=compare(losses["free_offense"], losses["joint"]),
                against_zero={a: compare(v, baseline) for a, v in losses.items()},
            )
        outcomes[scenario] = dict(benchmarks=benchmarks, boundaries=boundaries, failures=failures)
    return risks, outcomes


def promising(outcomes):
    def lower(item):
        return item is not None and item["direction"] == "lower"

    primary = {k: v["benchmarks"]["first_unit"] for k, v in outcomes.items()}
    return all(lower(primary[k]["free_minus_joint"]) for k in ("team_only", "portable")) and lower(
        primary["portable"]["against_zero"]["free_offense"]
    )


def run():
    inputs.pinned("docs/QB_CREDIT_RECOVERY_DESIGN.md", DESIGN)
    plan = json.loads(inputs.pinned("config/qb-recovery-v1.json", SETTINGS))
    inputs.pinned(qb_math.__file__, SOLVER)
    cells, weights = inputs.recover(SnapshotStore(pregame_pairs.LOCAL))
    pop = credit.Population.build(cells, weights)
    limit = credit.indistinguishable(pop, cells, plan["simulation_effect_sd"]["offense"])
    risks, outcomes = experiment(pop, plan, TRIALS)
    return dict(
        kind="synthetic-qb-credit-v1",
        design_sha256=DESIGN,
        settings_sha256=SETTINGS,
        season_sha256=inputs.SEASON,
        solver_sha256=SOLVER,
        code={
            p.name: sha256(p.read_bytes())
            for p in map(Path, (__file__, inputs.__file__, credit.__file__))
        },
        versions=dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__),
        seed=SEED,
        paired_trials=TRIALS,
        structure=dict(
            sha256=sha256(json_bytes(dict(cells=cells, weights=weights))),
            plays=int(pop.counts.sum()),
            player_team_games=len(cells),
            levels={k: len(v) for k, v in pop.names.items()},
            peers={k: len(v) for k, v in weights.items()},
        ),
        identification_stress=limit,
        known_variance=risks,
        reestimated=outcomes,
        free_offense_promising=promising(outcomes),
        synthetic_only=True,
        qualification_granted=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
