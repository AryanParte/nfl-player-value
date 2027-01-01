"""Exact synthetic costs of mistaking QB performance for independent team evidence."""

import json
from pathlib import Path
import socket

import numpy as np
from scipy.special import ndtr

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts import pregame_pairs, qb_credit_inputs as inputs, qb_credit_math as credit
from scripts import qb_credit_study as study

DESIGN = "e779a29eaa454339d2d620770d98a2b2faa521aa5b1b86cdf84424fa4888f579"


def composition(pop):
    """Map QB rates to the average QB effect on each offense's observed plays."""
    mix = np.zeros((len(pop.names["offense"]), len(pop.counts)))
    np.add.at(mix, (pop.index["offense"], pop.index["qb"]), 1)
    return mix / mix.sum(axis=1, keepdims=True)


def augmented_errors(d, scales, noise, tau, mix):
    """Propagate each independent latent effect and both noise sources directly."""
    ids = dict(zip(d.groups, d.group_indices, strict=True))
    q, o = ids["qb"], ids["offense"]
    precision = np.zeros(len(d.names))
    for g in d.groups:
        precision[ids[g]] = (noise / scales[g]) ** 2
    precision[o] += (noise / tau) ** 2
    # Solve only for the fitted QB rows of the penalized system.
    rows = np.linalg.solve(d.gram + np.diag(precision), np.eye(len(d.names))[:, q]).T
    mapped = rows @ d.gram
    measurement = (noise / tau) ** 2 * rows[:, o]
    nuisance = noise**2 * mapped @ rows.T + tau**2 * measurement @ measurement.T
    for g in ("offense", "defense", "game"):
        change = mapped[:, ids[g]]
        if g == "offense":
            change = change + measurement
        nuisance += scales[g] ** 2 * change @ change.T
    qb_error = mapped[:, q] - np.eye(len(q))

    def error(m):
        return nuisance + scales["qb"] ** 2 * m @ m.T

    return error(qb_error), error(qb_error + measurement @ mix)


def metrics(c, actual, nominal):
    truth = np.diag(c @ actual @ c.T)
    fitted = np.diag(c @ nominal @ c.T)
    if not np.all(np.isfinite(truth) & np.isfinite(fitted) & (truth > 0) & (fitted > 0)):
        raise ValueError("nonpositive or nonfinite benchmark variance")
    coverage = 2 * ndtr(study.Z95 * np.sqrt(fitted / truth)) - 1
    return dict(rmse_ep=float(np.sqrt(truth.mean())), mean_coverage=float(coverage.mean()))


def analyze(pop, plan, reference):
    d = pop.design("joint")
    sd, noise = plan["simulation_effect_sd"], plan["simulation_noise_sd"]
    tau = sd["offense"]
    precision = np.zeros(len(d.names))
    for g, ids in zip(d.groups, d.group_indices, strict=True):
        precision[ids] = sd[g] ** -2
    v = np.linalg.inv(d.gram / noise**2 + np.diag(precision))
    q, o = d.group_indices[:2]
    base = v[np.ix_(q, q)]
    cross = v[np.ix_(q, o)]
    gain = np.linalg.solve(v[np.ix_(o, o)] + tau**2 * np.eye(len(o)), cross.T).T
    clean = base - gain @ cross.T
    mix = composition(pop)
    shift = gain @ mix
    # The clean estimation error has covariance -clean with the true QB vector.
    dirty = clean - shift @ clean - clean @ shift.T + sd["qb"] ** 2 * shift @ shift.T
    clean_check, dirty_check = augmented_errors(d, sd, noise, tau, mix)
    out = {}
    for name, c in pop.contrasts.items():
        for computed, check in ((clean, clean_check), (dirty, dirty_check)):
            credit.agree(c @ computed @ c.T, c @ check @ c.T, 1e-7)
        if np.any(np.diag(c @ (base - clean) @ c.T) < -1e-8):
            raise ValueError("extra information increased variance")
        original = metrics(c, base, base)
        independent = metrics(c, clean, clean)
        contaminated = metrics(c, dirty, clean)
        credit.agree(original["rmse_ep"], reference[name]["portable_rmse"], 1e-7)
        for result in (original, independent):
            credit.agree(result["mean_coverage"], 0.95)
        out[name] = dict(
            original=original,
            independent=independent,
            contaminated=contaminated,
            clean_change_mse=independent["rmse_ep"] ** 2 - original["rmse_ep"] ** 2,
            contamination_change_mse=contaminated["rmse_ep"] ** 2 - independent["rmse_ep"] ** 2,
            gain_erased=contaminated["rmse_ep"] >= original["rmse_ep"],
        )
    return out


REFERENCE = "c9ca4ec7853ba27acdde59bf3e2b8318cc47f4a9b9cb52c939a32b81a2eb01a8"


def run():
    inputs.pinned("docs/QB_TEAM_SIGNAL_DESIGN.md", DESIGN)
    original = json.loads(inputs.pinned("docs/audits/2027-01-01-qb-credit.json", REFERENCE))
    plan = json.loads(inputs.pinned("config/qb-recovery-v1.json", original["settings_sha256"]))
    for filename in (credit.__file__, inputs.__file__, study.__file__):
        inputs.pinned(filename, original["code"][Path(filename).name])
    cells, weights = inputs.recover(SnapshotStore(pregame_pairs.LOCAL))
    if sha256(json_bytes(dict(cells=cells, weights=weights))) != original["structure"]["sha256"]:
        raise ValueError("measurement workload drift")
    pop = credit.Population.build(cells, weights)
    return dict(
        kind="qb-team-signal-v1",
        design_sha256=DESIGN,
        credit_sha256=REFERENCE,
        code_sha256=sha256(Path(__file__).read_bytes()),
        synthetic_only=True,
        ranking_ready=False,
        benchmarks=analyze(pop, plan, original["known_variance"]["joint"]),
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
