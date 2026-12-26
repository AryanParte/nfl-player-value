"""Offline sensitivity of archived signed QB contrasts. No individual output."""

import json
from pathlib import Path
import socket

import numpy as np
import scipy

from nfl_value.continuous_cli import load_context
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.multiseason_math import variance_cells
from nfl_value.powered_reference import forbid_network
from nfl_value.variance_mixture import integrate, moments
from scripts.qb_allocation import check, distribution, report, stress
from scripts.qb_components import incidence
from scripts.qb_support_study import BENCHMARKS, PLAN, contrasts


def pinned(path, digest):
    raw = Path(path).read_bytes()
    if sha256(raw) != digest:
        raise ValueError(f"frozen input changed at {path}")
    return raw


def reconstruct(ctx, prepared, matrix, plan):
    model = ctx["models"]["evolving"]
    cells = variance_cells(prepared, "evolving", plan)
    if (
        len(cells) != 625
        or [c["precision"] for c in cells] != model["precision_cells"]
        or prepared.game_names != model["training_games"]
        or plan != ctx["parent"]["plan"]
    ):
        raise ValueError("archived variance or game order differs")
    fit = integrate(
        prepared,
        [p["offense_epa"] for p in ctx["rows"]],
        matrix,
        cells,
        shape=plan["noise_prior_shape"],
        scale=plan["noise_prior_scale"],
    )
    check(fit["weights"][:, 0], model["posterior_cell_weights"], "posterior weights")
    check(np.max(abs(fit["coefficient_mean"] - model["coefficients"])), 0, "coefficient means")
    game_coefficients = [model["game_coefficients"][g] for g in prepared.game_names]
    check(np.max(abs(fit["game_mean"] - game_coefficients)), 0, "game coefficients")
    expected = np.array(
        [player["benchmarks"][b]["expected_points"] for b in BENCHMARKS for player in ctx["values"]]
    )
    error = np.max(np.abs(moments(fit)[0][:, 0] - expected))
    check(error, 0, "archived EP")
    return fit, cells, float(error)


def analyze(prepared, matrix, counts, graph, fit, cells):
    n = len(counts)
    if len(matrix) != n * len(BENCHMARKS) or np.any(counts <= 0):
        raise ValueError("full observed cohort for all three benchmarks required")
    # Player IDs are sorted. Resolve workload ties by the first ID.
    anchor = int(np.argmax(counts))
    i, j = np.triu_indices(n, 1)
    left, right = [np.concatenate([q + k * n for k in range(len(BENCHMARKS))]) for q in (i, j)]
    result = stress(prepared, matrix, graph, fit, cells, (left, right), anchor)
    benchmarks = {}
    for k, key in enumerate(BENCHMARKS):
        rows = slice(n * k, n * (k + 1))
        mean = result.mean[rows]
        common = result.common_ep[rows]
        # Unit-opportunity loadings cancel the shared benchmark exactly
        # when both QB-years belong to the same connected component.
        per_play = graph.shifts[rows] / counts[:, None]
        same = np.max(abs(per_play[i] - per_play[j]), axis=1) < 1e-10
        pair_bound = result.pair_radius_one_ep[k * len(i) : (k + 1) * len(i)]
        differences = mean[i] - mean[j]
        shifts = common[i] - common[j]
        check(pair_bound[same & (counts[i] == counts[j])], 0, "same-volume within group")
        benchmarks[key] = {
            "signed": report(mean, result.radius_one_ep[rows], common),
            "pairs": report(differences, pair_bound, shifts),
            "same_component_pairs": report(differences[same], pair_bound[same], shifts[same]),
            "same_component_equal_volume": int(np.sum(same & (counts[i] == counts[j]))),
            "variance_shares": {
                name: distribution((v / result.variance)[rows])
                for name, v in (
                    ("allocation", result.allocation),
                    ("other_conditional", result.other_conditional),
                    ("between_settings", result.between_cells),
                )
            },
        }
    return benchmarks, result.max_play_change


def archive():
    """Use one set of pinned inputs and precision settings for both analyses."""
    original = pinned(
        "config/multiseason-v1.json",
        "2a79a33c04e9f193b8891bf289aca71abd6c79d9ca8fec6999ea347f815edd55",
    )
    # This loader revalidates the original parent, sources and QB cohort.
    # Only its finite parent supplies model settings here.
    wrapper = json.loads(
        pinned(PLAN, "c3c344da3f999af64240fc69bb085ea49fc7aacfc43d9eefb25ebbf77d0da869")
    )
    ctx = load_context(
        SnapshotStore(Path("data/raw/source-snapshots")),
        SnapshotStore(Path("data/derived/offensive-inputs")),
        SnapshotStore(Path("data/derived/multiseason")),
        wrapper,
    )
    prepared, matrix, counts = contrasts(ctx)
    graph = incidence(ctx["rows"], prepared.names, matrix)
    fit, cells, error = reconstruct(ctx, prepared, matrix, json.loads(original))
    provenance = {
        "finite_plan_sha256": sha256(original),
        "parent_report": wrapper["parent_report"],
        "training_rows_sha256": ctx["models"]["evolving"]["training_rows_sha256"],
        "games": ctx["parent"]["season"]["games"],
        "opportunities": int(counts.sum()),
        "players": len(counts),
        "cells": len(cells),
        "max_archived_mean_error_ep": error,
    }
    return (prepared, matrix, counts, graph, fit, cells), provenance


def run():
    design = pinned(
        "docs/QB_ALLOCATION_DESIGN.md",
        "739451f79b108acf0674a4fb686e85c2d694b8f435766a534701d0b4a8b84d7e",
    )
    data, provenance = archive()
    results, movement = analyze(*data)
    return {
        "study": "qb-allocation-sensitivity-v1",
        "scope": "Consumed finite-grid QB design through November 7. No continuous-model transfer or admission.",
        "ranking_ready": False,
        "design_sha256": sha256(design),
        **provenance,
        "scripts": {
            name: sha256(Path("scripts", name).read_bytes())
            for name in (
                "qb_allocation.py",
                "qb_allocation_study.py",
                "qb_components.py",
                "qb_support_study.py",
            )
        },
        "environment": {"numpy": np.__version__, "scipy": scipy.__version__},
        "max_anchor_play_change_per_sigma": movement,
        "summary_order": ["min", "median", "mean", "max"],
        "benchmarks": results,
    }


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
