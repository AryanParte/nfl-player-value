"""Frozen, aggregate-only prediction diagnostic for QBs observed on a new team."""

from collections import defaultdict
from dataclasses import dataclass
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
import socket
import sys

import numpy as np
import scipy

from nfl_value import qb_math, qb_recovery
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts import qb_mover_data as data

COUNTS = "336d2a23169d3ec4757f44e395820e19506c4f2aa467e7927d51f50e69815a95"
RECOVERY = "308911003cb9faa21f2d347cb7526dde3faa3575efc8356138f063f8e0659cb8"
ARMS = ("team", "joint", "without_qb")
PRIMARY = ("joint_minus_team", "joint_minus_without_qb")


def check(actual, expected):
    if not isfinite(actual - expected) or abs(actual - expected) > 1e-9:
        raise ValueError("prediction or loss did not reconcile")


def forecast(train, test, variant, plan, unseen_qbs):
    prepared = qb_math.design(train, variant)
    model, _ = qb_math.fit(prepared, [r["offense_epa"] for r in train], plan)
    predictions, unseen = qb_math.predict(model, test)
    expected = {"game": len(test)}
    if variant == "joint" and unseen_qbs:
        expected["qb"] = len(unseen_qbs)
    if unseen != expected:
        raise ValueError("unknown teams, repeated games or QB vocabulary drift")
    for i, pred in enumerate(predictions):
        if pred["components"]["game"] != 0 or (
            i in unseen_qbs and variant == "joint" and pred["components"]["qb"] != 0
        ):
            raise ValueError("nonzero prediction for missing effect")
    return predictions, dict(
        model_sha256=sha256(json_bytes(model)),
        predictions_sha256=qb_math.row_digest(predictions),
        variance_ratios=model["variance_ratios"],
        boundary_groups=model["boundary_groups"],
        optimizer_attempts=model["optimizer_attempts"],
        unseen=unseen,
    )


@dataclass(frozen=True)
class Loss:
    qb: str
    destination: str
    game: str
    error_squared: dict[str, float]
    qb_shift_squared: float
    twice_qb_residual_product: float


def paired(row, team, joint):
    y = row["offense_epa"]
    for pred in (team, joint):
        if pred["observed_epa"] != y or any(
            pred[k] != row[k] for k in ("game_id", "play_id", "qb", "offense_team")
        ):
            raise ValueError("unpaired predictions")
    parts = joint["components"]
    without = joint["predicted_epa"] - parts["qb"]
    check(without, fsum(parts[k] for k in ("context", "offense", "defense", "game")))
    estimates = dict(team=team["predicted_epa"], joint=joint["predicted_epa"], without_qb=without)
    squared = {name: (y - value) ** 2 for name, value in estimates.items()}
    for arm in ("team", "without_qb"):
        d = estimates["joint"] - estimates[arm]
        check(squared["joint"] - squared[arm], d * d - 2 * d * (y - estimates[arm]))
    # This sign separates a poor direction from a change too large for its alignment.
    shift = parts["qb"]
    return Loss(
        row["qb"], row["offense_team"], row["game_id"], squared, shift**2, 2 * shift * (y - without)
    )


def mean(values):
    return fsum(values) / len(values)


def per_player(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row.qb].append(row.error_squared)
    return {
        qb: {arm: mean([r[arm] for r in plays]) for arm in ARMS} for qb, plays in grouped.items()
    }


def differences(players):
    def delta(a, b):
        return mean([p[a] - p[b] for p in players.values()])

    return dict(
        joint_minus_team=delta("joint", "team"),
        joint_minus_without_qb=delta("joint", "without_qb"),
        without_qb_minus_team=delta("without_qb", "team"),
    )


def summary(rows):
    if not rows:
        return None
    players = per_player(rows)
    mse = {a: mean([p[a] for p in players.values()]) for a in ARMS}
    comparisons = {}
    for arm in ("team", "without_qb"):
        gaps = [p["joint"] - p[arm] for p in players.values()]
        comparisons[arm] = dict(
            lower=sum(g < 0 for g in gaps),
            tied=sum(g == 0 for g in gaps),
            higher=sum(g > 0 for g in gaps),
        )
    return dict(
        plays=len(rows),
        qbs=len(players),
        equal_qb_mse=mse,
        equal_qb_rmse={a: sqrt(v) for a, v in mse.items()},
        pooled_rmse={a: sqrt(mean([r.error_squared[a] for r in rows])) for a in ARMS},
        equal_qb_mse_delta=differences(players),
        joint_vs=comparisons,
    )


def qb_expansion(rows):
    grouped = defaultdict(list)
    for r in rows:
        grouped[r.qb].append(r)
    size = mean([mean([r.qb_shift_squared for r in group]) for group in grouped.values()])
    alignment = mean(
        [mean([r.twice_qb_residual_product for r in group]) for group in grouped.values()]
    )
    check(size - alignment, differences(per_player(rows))["joint_minus_without_qb"])
    return dict(mean_squared_qb_shift=size, twice_mean_shift_times_residual=alignment)


def deletions(rows, group):
    """Delete only test observations, then rebuild QB means and the denominator."""
    by_unit = defaultdict(int)
    for r in rows:
        by_unit[group(r)] += 1
    kept = []
    for unit, size in by_unit.items():
        rest = [r for r in rows if group(r) != unit]
        if rest:
            kept.append((size, differences(per_player(rest))))
    result = dict(units=len(by_unit), empty=len(by_unit) - len(kept))
    for key in PRIMARY:
        values = [d[key] for _, d in kept]
        largest = [d[key] for n, d in kept if n == max(by_unit.values())]
        result[key] = (
            dict(
                minimum=min(values),
                maximum=max(values),
                nonnegative=sum(v >= 0 for v in values),
                after_largest_exposure=sorted(largest),
            )
            if values
            else None
        )
    return result


def sensitivity(rows, labels):
    groups = dict(
        qb=lambda r: r.qb,
        destination=lambda r: r.destination,
        game=lambda r: r.game,
        block=lambda r: labels[r.qb],
    )
    omitted = {name: deletions(rows, key) for name, key in groups.items()}
    delta = differences(per_player(rows))
    stable = all(delta[k] < 0 for k in PRIMARY) and all(
        r["empty"] == 0 and all(r[k]["maximum"] < 0 for k in PRIMARY) for r in omitted.values()
    )
    return dict(
        mover_qb_expansion=qb_expansion(rows), delete_one=omitted, stable_descriptive_gain=stable
    )


def evaluate(train, test, strata, labels, plan):
    predictions, fits = {}, {}
    for variant in ("team", "joint"):
        predictions[variant], fits[variant] = forecast(
            train, test, variant, plan, set(strata["unseen"])
        )
    losses = [
        paired(r, t, j)
        for r, t, j in zip(test, predictions["team"], predictions["joint"], strict=True)
    ]
    cohorts = {k: [losses[i] for i in indices] for k, indices in strata.items()}
    return dict(
        training_sha256=qb_math.row_digest(train),
        test_sha256=qb_math.row_digest(test),
        fits=fits,
        strata={k: summary(rows) for k, rows in cohorts.items()},
        **sensitivity(cohorts["mover"], labels),
    )


def run():
    plan = json.loads(data.pinned("config/qb-recovery-v1.json", RECOVERY))
    qb_recovery.validate_plan(plan)
    data.pinned("docs/audits/2026-12-31-qb-mover-counts.json", COUNTS)
    report, windows = data.run()
    if sha256(json_bytes(report)) != COUNTS:
        raise ValueError("cohorts differ from the committed count report")
    return dict(
        kind="qb-mover-prediction-v1",
        counts_sha256=COUNTS,
        recovery_settings_sha256=RECOVERY,
        code={
            p.name: sha256(p.read_bytes())
            for p in map(Path, (__file__, qb_math.__file__, qb_recovery.__file__))
        },
        versions=dict(python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__),
        windows={
            str(year): evaluate(*window, plan)
            if report["windows"][str(year)]["descriptive_feasible"]
            else None
            for year, window in windows.items()
        },
        primary_window="2026",
        retrospective=True,
        uncertainty_calibrated=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
