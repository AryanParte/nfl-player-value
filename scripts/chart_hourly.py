"""Whole-hour sensitivity to chart timing on one fixed, retrospective QB design."""

from bisect import bisect_left
from collections import defaultdict
from datetime import timedelta
import json
from math import fsum
from pathlib import Path
import socket
import sys

import numpy as np

from nfl_value.ingestion import SnapshotStore, json_bytes, replay, sha256
from nfl_value.powered_reference import forbid_network
from nfl_value.pregame_inputs import _rows
from nfl_value.qb_recovery import prepare
from nfl_value.qb_recovery_cli import load_evidence
from nfl_value.source_audit import aware_time
from scripts import chart_sensitivity, chart_timing
from scripts.qb_allocation_study import pinned


class SnapshotIndex:
    def __init__(self, rows):
        self.groups = defaultdict(list)
        times = defaultdict(set)
        for row in rows:
            t = aware_time(row["dt"])
            times[row["team"]].add(t)
            self.groups[row["team"], t].append(row)
        self.times = {k: sorted(v) for k, v in times.items()}

    def select(self, games, hour):
        chosen = {}
        rows = {}
        for g in games:
            times = self.times.get(g.team_id, [])
            i = bisect_left(times, g.kickoff - timedelta(hours=hour))
            t = times[i - 1] if i else None
            chosen[g.team_id, g.game_id] = t
            if t:
                rows[g.team_id, t] = self.groups[g.team_id, t]
        cells = chart_timing.chart(games, (x for group in rows.values() for x in group), hour)
        if any(cell.time != chosen[team, game] for (team, game, _), cell in cells.items()):
            raise ValueError("chart index and selector disagree")
        return cells


def classify(values):
    values = np.asarray(values)
    if not np.isfinite(values).all():
        raise ValueError("nonfinite comparison")
    return np.where(abs(values) <= 1e-8, 0, np.sign(values))


def decisions(old, new):
    i, j = np.triu_indices(len(old), 1)
    result = {}
    for key, a, b in (("signed", old, new), ("pairs", old[i] - old[j], new[i] - new[j])):
        sign = classify(a) * classify(b)
        result[key] = set(np.flatnonzero(sign < 0))
        result[key + "_ties"] = set(np.flatnonzero(sign == 0))
    return result


def verify_reversals(ctx, view, games, report):
    """Compare actual pair identities via team means and the archived ledger shift."""
    model = ctx["models"]["evolving"]
    coeff = dict(zip(model["names"], model["coefficients"], strict=True))

    def effect(p):
        return coeff["qb/" + p] + coeff["innovation/2026/" + p]

    by_team = defaultdict(list)
    for g in games:
        cell = view[g.team_id, g.game_id, "QB"]
        by_team[g.team_id].append(effect(cell.members[0][0]))
    center = fsum(fsum(v) / len(v) for v in by_team.values()) / len(by_team)
    players = ctx["values"]
    old = np.array([p["benchmarks"]["first_unit"]["expected_points"] for p in players])
    counts = np.array([p["opportunities"] for p in players])
    shifted = old - counts * report["benchmark_change_ep_per_dropback"]
    direct = counts * (np.array([effect(p["player_id"]) for p in players]) - center)
    chart_sensitivity.verify(shifted, direct)
    answer = decisions(old, direct)
    if answer != decisions(old, shifted):
        raise ValueError("different reversal identities")
    for key in ("signed", "pairs"):
        if (
            len(answer[key]) != report[key]["reversals"]
            or len(answer[key + "_ties"]) != report[key]["ties_either"]
        ):
            raise ValueError("different reversal counts")
    return answer


def overlap(outcomes):
    if not outcomes:
        raise ValueError("no complete leads")
    result = {}
    for key in outcomes[0]:
        sets = [d[key] for d in outcomes]
        result[key] = {
            "any": len(set.union(*sets)),
            "every": len(set.intersection(*sets)),
            "max_at_one_hour": max(map(len, sets)),
        }
    return result


def profile(ctx, games, evidence, cutoff, index, parent):
    anchors = {0: "primary", 24: "day_before", 48: "two_days_before"}
    weights = chart_timing.cell_weights(games)
    base = index.select(games, 0)
    ranges = []
    previous = None
    decisions_by_hour = []
    missing = set()
    defects = set()
    groups = set()
    for hour in range(49):
        cells = chart_timing.reconcile(base, index.select(games, hour))
        membership = chart_timing.compare(weights, base, cells, "QB")
        score = chart_sensitivity.evaluate(ctx, evidence, games, cutoff, cells, reference=hour == 0)
        if hour in anchors:
            checkpoint = {
                "membership": {
                    role: chart_timing.compare(weights, base, cells, role)
                    for role in chart_timing.ROLES
                },
                "qb": score,
            }
            if checkpoint != parent["results"][anchors[hour]]:
                raise ValueError("indexed selection differs from full scan")
        state = []
        for key, cell in sorted(cells.items()):
            team, game, role = key
            if role != "QB":
                continue
            state.append((key, cell.issues, cell.members))
            if "missing_formation" in cell.issues:
                missing.add((team, game))
                defects.add((team, cell.time))
                ids = tuple(sorted({int(r["pos_grp_id"]) for r in index.groups[team, cell.time]}))
                if 21 in ids:
                    raise ValueError("unexpected offensive group")
                groups.add(ids)
        if score["complete"]:
            decisions_by_hour.append(verify_reversals(ctx, cells, games, score))
        summary = {"membership": membership, "qb": score}
        if previous == (state, summary):
            ranges[-1]["last_hour"] = hour
        else:
            ranges.append(dict(first_hour=hour, last_hour=hour, **summary))
        previous = (state, summary)
    return {
        "complete_hours": len(decisions_by_hour),
        "missing_formation": {
            "team_games": len(missing),
            "snapshots": len(defects),
            "observed_group_sets": sorted(groups),
        },
        "complete_only": overlap(decisions_by_hour),
        "ranges": ranges,
    }


def run(report_path):
    design = pinned(
        "docs/QB_CHART_HOURLY_DESIGN.md",
        "0bb2fdb4f30622a14dc87f5555a43b7f98867275c3e688d85abbe87c867d8852",
    )
    report = pinned(report_path, "0d9449102d0d493953ba73db59ab457da4e6db43d0d97dc4a259c1055e6ffd96")
    original = json.loads(report)
    for name, digest in original["code"].items():
        pinned(Path("scripts", name), digest)
    raw = SnapshotStore("data/raw/source-snapshots")
    store = SnapshotStore("data/derived/multiseason")
    parent = json.loads(store.read(original["parent"], manifest=True))
    depth = replay(raw, original["archive_chart"])
    cutoff = aware_time(parent["evidence_cutoff"])
    source = parent["input_reports"]["seasons"]["2026"]
    ledger, evidence, games, _ = load_evidence(
        raw,
        SnapshotStore("data/derived/offensive-inputs"),
        source["offensive"],
        source["weekly_rosters"],
        cutoff=cutoff,
    )
    current, _ = prepare(ledger, evidence, season=2026, low_week=1, high_week=18)
    if len(current) != 8996 or len(games) != 244 or any(p["week"] >= 10 for p in current):
        raise ValueError("wrong timing archive")
    ctx = dict(
        parent=parent,
        current=current,
        models=json.loads(store.read(parent["objects"]["models"])),
        values=json.loads(store.read(parent["objects"]["predictions"]))["estimates"]["evolving"],
    )
    index = SnapshotIndex(_rows(raw.read(depth["objects"]["raw"]), {"pos_grp"}))
    return dict(
        design_sha256=sha256(design),
        first_report_sha256=sha256(report),
        code_sha256=sha256(Path(__file__).read_bytes()),
        ranking_ready=False,
        **profile(ctx, games, evidence, cutoff, index, original),
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run(sys.argv[1])).decode(), end="")
