"""Replay the frozen QB support diagnostic offline. Emit aggregate evidence only."""

from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np
import scipy

from nfl_value.continuous_cli import load_context
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.multiseason_math import contrast, design
from nfl_value.powered_reference import forbid_network
from nfl_value.qb_math import row_digest
from scripts.qb_components import incidence
from scripts.qb_support import inclusion, support


PLAN = Path("config/continuous-variance-v1.json")
DESIGN = Path("docs/QB_SUPPORT_DESIGN.md")
CHECK = Path("docs/QB_COMPONENT_CHECK.md")
BENCHMARKS = ("first_unit", "equal_player", "opportunity_weighted")


def contrasts(ctx):
    rows = ctx["rows"]
    current = ctx["current"]
    counts = Counter(p["qb"] for p in current)
    weights = ctx["parent"]["season"]["benchmark_weights"]
    model = ctx["models"]["evolving"]
    if (
        len(rows) != 48776
        or len(current) != 8996
        or len({p["game_id"] for p in current}) != 122
        or len(counts) != 57
        or set(weights) != set(BENCHMARKS)
        or ctx["parent"]["plan"]["null_relative_cutoff"] != 1e-10
        or row_digest(rows) != model["training_rows_sha256"]
    ):
        raise ValueError("archived QB support population or plan changed")
    players = sorted(counts)
    prepared, _ = design(
        rows,
        "evolving",
        scoring_season=2026,
        extra_qbs=set().union(*(w.keys() for w in weights.values())),
    )
    if prepared.names != model["names"] or len(prepared.game_names) != 666:
        raise ValueError("archived QB support design changed")
    matrix = np.vstack(
        [
            contrast(prepared.names, p, counts[p], weights[key], season=2026)
            for key in BENCHMARKS
            for p in players
        ]
    )
    return prepared, matrix, np.array([counts[p] for p in players])


def _distribution(values):
    if not len(values):
        return None
    if not np.isfinite(values).all():
        raise ValueError("nonfinite summary")
    return [round(float(f(values)), 10) for f in (np.min, np.median, np.mean, np.max)]


def summaries(values, counts, *, valid=None):
    median = np.median(counts)
    slices = {
        "all": np.ones(len(counts), dtype=bool),
        "single": counts == 1,
        "lower": counts < median,
        "upper": counts >= median,
    }
    if valid is not None:
        slices = {k: mask & valid for k, mask in slices.items()}
    return {
        name: {
            "n": int(mask.sum()),
            **{key: _distribution(v[mask]) for key, v in values.items()},
        }
        for name, mask in slices.items()
    }


def study(prepared, matrix, counts, precision, graph):
    result = support(prepared, matrix, precision)
    current = result.repeated[1]
    diagnostics = {
        "current_over_prior": current / result.prior,
        "twice_over_prior": result.repeated[2] / result.prior,
        "tenfold_over_prior": result.repeated[10] / result.prior,
        "floor_over_prior": result.floor / result.prior,
        "floor_over_current": result.floor / current,
        **{f"{k}_over_current": v / current for k, v in result.error_terms.items()},
    }
    if precision == 400:
        diagnostics.update({f"coverage_{k}": v for k, v in inclusion(result).items()})
    by_benchmark = {}
    for i, key in enumerate(BENCHMARKS):
        block = slice(i * len(counts), (i + 1) * len(counts))
        values = {k: v[block] for k, v in diagnostics.items()}
        # Exclude numerically zero denominators and report the exact denominator count.
        positive = result.floor[block] > 1e-8 * result.prior[block]
        ratios = np.divide(
            result.oracle_floor[block],
            result.floor[block],
            where=positive,
            out=np.zeros(len(counts)),
        )
        by_benchmark[key] = {
            "variance_and_coverage": summaries(values, counts),
            "oracle_over_floor": summaries({"ratio": ratios}, counts, valid=positive),
        }
    return {
        "incidence_check": graph.verify(result, precision),
        "projected_rank": result.rank,
        "oracle_rank": result.oracle_rank,
        "max_solver_error_over_prior": result.solver_error,
        "max_decomposition_error_over_prior": result.decomposition_error,
        "benchmarks": by_benchmark,
    }


def run():
    plan_bytes = PLAN.read_bytes()
    if (
        sha256(plan_bytes) != "c3c344da3f999af64240fc69bb085ea49fc7aacfc43d9eefb25ebbf77d0da869"
        or sha256(CHECK.read_bytes())
        != "e79630d2363b7902f7108e5e517db93b366bbaf4db0db697126278ccf8870ff0"
        or sha256(DESIGN.read_bytes())
        != "d08ec2985f4811b8ac59c88cd36ba30b98a087b8173c69c846fb470a655da041"
    ):
        raise ValueError("frozen QB support inputs changed")
    plan = json.loads(plan_bytes)
    ctx = load_context(
        SnapshotStore(Path("data/raw/source-snapshots")),
        SnapshotStore(Path("data/derived/offensive-inputs")),
        SnapshotStore(Path("data/derived/multiseason")),
        plan,
    )
    prepared, matrix, counts = contrasts(ctx)
    graph = incidence(ctx["rows"], prepared.names, matrix)
    return {
        "experiment": "qb-support-v1",
        "ranking_ready": False,
        "scope": "Consumed design only. Conditional Gaussian variance ratios and analytical marginal coverage.",
        "component_check_sha256": sha256(CHECK.read_bytes()),
        "design_sha256": sha256(DESIGN.read_bytes()),
        "plan_sha256": sha256(plan_bytes),
        "parent_report": plan["parent_report"],
        "training_rows_sha256": row_digest(ctx["rows"]),
        "weights_sha256": sha256(json_bytes(ctx["parent"]["season"]["benchmark_weights"])),
        "scripts": {
            name: sha256(Path("scripts", name).read_bytes())
            for name in ("qb_support.py", "qb_components.py", "qb_support_study.py")
        },
        "environment": {"numpy": np.__version__, "scipy": scipy.__version__},
        "rows": int(prepared.x.shape[0]),
        "games": len(prepared.game_names),
        "fixed_context_columns": prepared.fixed_count,
        "random_columns": len(prepared.names) - prepared.fixed_count + len(prepared.game_names),
        "current_games": len({p["game_id"] for p in ctx["current"]}),
        "current_opportunities": int(counts.sum()),
        "players": len(counts),
        "median_opportunities": float(np.median(counts)),
        "summary_order": ["min", "median", "mean", "max"],
        "assumed_qb_precision": {
            str(p): study(prepared, matrix, counts, p, graph) for p in (400, 100, 1600)
        },
    }


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
