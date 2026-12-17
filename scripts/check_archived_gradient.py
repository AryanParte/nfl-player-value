"""One bounded parity and timing check on the frozen real QB design."""

import json
from pathlib import Path
import socket
import subprocess
import sys
from time import perf_counter

import numpy as np

from nfl_value.conditional_archive import SquareRootTarget
from nfl_value.conditional_cli import environment
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts import archived_reference as archive, check_posterior_gradient as known
from scripts.posterior_gradient import GradientCell

SEED = 2026121702
SOURCES = (
    "scripts/check_archived_gradient.py",
    "scripts/posterior_gradient.py",
    "scripts/check_posterior_gradient.py",
    known.DESIGN,
)


def fingerprint(result):
    return sha256(
        json_bytes(
            [
                {k: np.asarray(v).tolist() for k, v in result[0].items()},
                result[1].tolist(),
                result[2].tolist(),
            ]
        )
    )


def measure(target, contrasts, shifts, point, j, compare_derivative):
    query = GradientCell(target, contrasts, shifts)
    result = dict(point=j, eta=point.tolist(), passed=False)
    samples = {}
    for kind in (("baseline", "augmented") if j % 2 == 0 else ("augmented", "baseline")) + (
        "repeat",
    ):
        count = target.evaluations
        t0 = perf_counter()
        samples[kind] = (
            target.conditional(point, contrasts) if kind == "baseline" else query.evaluate(point)
        )
        result[kind] = perf_counter() - t0
        if target.evaluations - count != 1:
            raise ValueError("extra conditional solve")
    cell, _, gradient = samples["augmented"]
    result.update(
        parity=known.parity(cell, samples["baseline"]),
        digest=fingerprint(samples["augmented"]),
        deterministic=fingerprint(samples["repeat"]) == fingerprint(samples["augmented"]),
    )
    if compare_derivative:

        def objective(x):
            likelihood = target.conditional(x, contrasts)["log_likelihood"][0]
            return np.array([likelihood + target.prior(x, s)[0] for s in shifts])

        numerical = known.derivative(objective, point).T
        result["maximum_derivative_error"] = float(np.abs(numerical - gradient).max())
    result["passed"] = (
        result["parity"] <= 1e-10
        and result["deterministic"]
        and result.get("maximum_derivative_error", 0) <= 1e-5
    )
    return result


def summarize(rows, calls, elapsed):
    groups = {"coarse": (12, 68, 157952), "fine": (2, 6, 2048)}
    if set(rows) != set(groups) or set(calls) != set(groups):
        raise ValueError("both production residual modes required")
    times = {}
    valid = True
    for key, (n, limit, _) in groups.items():
        group = rows[key]
        if (
            [r["point"] for r in group] != list(range(n))
            or calls[key] != limit
            or not all(r["passed"] for r in group)
        ):
            valid = False
            continue
        for j, row in enumerate(group):
            if ("maximum_derivative_error" in row) != (key == "coarse" and j < 2) or not all(
                np.isfinite(row[k]) and row[k] > 0 for k in ("baseline", "augmented", "repeat")
            ):
                raise ValueError("incomplete timing or derivative checks")
        times[key] = {k: sum(r[k] for r in group) / n for k in ("baseline", "augmented", "repeat")}
    projection = (
        sum(
            count * max(times[k]["augmented"], times[k]["repeat"])
            for k, (_, _, count) in groups.items()
        )
        if valid
        else None
    )
    return dict(
        passed=bool(valid and 0 < elapsed <= 300 and projection <= 7200),
        complete_and_correct=valid,
        average_seconds=times,
        projected_point_seconds=projection,
        elapsed=elapsed,
        calls=calls,
        rows=rows,
    )


def evaluate(d, y, contrasts, parent, plan):
    shifts = [0.0, *plan["qb_prior_mean_shifts"]]
    points = np.random.default_rng(SEED).normal(
        plan["log_precision_mean"], plan["log_precision_sd"], (12, 4)
    )
    started = perf_counter()
    rows, calls = {}, {}
    for mode, n, cap in (("coarse", 12, 68), ("fine", 2, 6)):
        target = SquareRootTarget(
            d,
            y,
            known.GROUPS,
            parent,
            plan,
            evaluation_limit=cap,
            deadline=started + 300,
            original_residual=mode == "fine",
        )
        rows[mode] = []
        for j, point in enumerate(points[:n]):
            try:
                row = measure(target, contrasts, shifts, point, j, mode == "coarse" and j < 2)
            except (ArithmeticError, ValueError, np.linalg.LinAlgError) as exc:
                row = dict(point=j, passed=False, error=str(exc))
            rows[mode].append(row)
        calls[mode] = target.evaluations
    return summarize(rows, calls, perf_counter() - started)


def run():
    if subprocess.check_output(
        ["git", "status", "--porcelain", "--", "scripts", "config", known.DESIGN]
    ):
        raise ValueError("commit the producer and frozen design before checking the archive")
    revision = committed_revision()
    synthetic = known.check()
    if not synthetic["passed"]:
        raise ValueError("synthetic checks failed")
    plan = json.loads(Path("config/archived-powered-reference-v3.json").read_bytes())

    def progress(message):
        print(message, file=sys.stderr, flush=True)

    auth = archive.authorize(plan, progress)
    bundle = archive.load_archive(plan, progress)
    context, parent, _, primary = bundle[:4]
    d, y, contrasts, variant, _, _, _, identity = archive.prepare(plan, bundle, "real_evolving")
    if variant != "evolving" or len(contrasts) != 171 or len(identity["shifts"]) != 3:
        raise ValueError("expected the full archived QB contrast family")
    result = evaluate(d, y, contrasts, context["parent"]["plan"], parent["plan"])
    return dict(
        revision=revision,
        seed=SEED,
        design_sha256=known.DESIGN_HASH,
        source_sha256={n: sha256(Path(n).read_bytes()) for n in SOURCES},
        environment=environment({"plan_version": 2}),
        synthetic_sha256=sha256(json_bytes(synthetic)),
        authorization_sha256=sha256(json_bytes(auth)),
        kernel=auth["known_source"],
        archive_plan=archive.PLAN_HASH,
        evidence_cutoff=primary["evidence_cutoff"],
        response_sha256=identity["response_sha256"],
        contrasts_sha256=sha256(np.asarray(contrasts, dtype="<f8").tobytes()),
        contrasts=len(contrasts),
        shifts=identity["shifts"],
        design_shape=list(d.x.shape),
        games=len(d.game_names),
        result=result,
        numerical_certified=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    report = run()
    print(json_bytes(report).decode(), end="")
    raise SystemExit(0 if report["result"]["passed"] else 1)
