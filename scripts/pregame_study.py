"""Reconstruct the pregame cohort and compare retained releases entirely offline."""

import argparse
from collections import Counter
from pathlib import Path
import socket

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts import chart_timing as charts
from scripts import pregame_evidence as evidence
from scripts import pregame_pairs as pairs
from scripts import pregame_releases as frozen
from scripts.qb_allocation_study import pinned

STORE = Path("data/derived/pregame-evidence-v1")
DATES = ("2026-12-27", "2026-12-28")
WEEKS = (13, 14, 15)


def provenance():
    pinned(frozen.DESIGN, frozen.PIN)
    files = [Path(m.__file__) for m in (charts, evidence, pairs, frozen)] + [Path(__file__)]
    return dict(
        design_sha256=frozen.PIN,
        code={p.name: sha256(p.read_bytes()) for p in files},
        ranking_ready=False,
        qualification_granted=False,
        completion_verified=False,
    )


def prospective(today, store, *, expected=None):
    games = today.window(dates=DATES)
    view, selected = evidence.lock(games, [today])
    rows = evidence.evidence_rows(games, view, selected)
    meta = dict(
        kind="scheduled-first-units-v1",
        dates=DATES,
        source=today.provenance,
        team_games=len(games),
        **provenance(),
    )
    body = json_bytes(dict(**meta, rows=rows))
    if expected is None:
        key = store.put(body, manifest=True)
    else:
        key = expected
    if store.read(key, manifest=True) != body:
        raise ValueError("pregame lock does not reproduce")
    return dict(
        **meta, lock_sha256=key, roles={r: evidence.benchmark(games, r, view) for r in charts.ROLES}
    )


def history(today, archives, local):
    games = today.window(weeks=WEEKS)
    if any(not g.kickoff or g.kickoff >= today.available for g in games):
        raise ValueError("retrospective schedule window incomplete")
    reference = charts.chart(games, today.rows(), observed=today.observed)
    windows = {str(w): today.window(weeks=(w,)) for w in WEEKS}
    windows["all"] = games
    results = {}
    for key, sources in (("releases", archives), ("plus_local", [*archives, local])):
        view, selected = evidence.lock(games, sources)
        verified = charts.reconcile(reference, view)
        results[key] = {}
        for window, sides in windows.items():
            results[key][window] = dict(
                team_games=len(sides),
                source_counts=dict(
                    Counter(selected[g.team_id, g.game_id] or "missing" for g in sides)
                ),
                roles={
                    r: dict(
                        pregame=evidence.benchmark(sides, r, view),
                        comparison=evidence.benchmark(sides, r, verified, reference),
                    )
                    for r in charts.ROLES
                },
            )
    return dict(
        kind="retained-chart-comparison-v1",
        **provenance(),
        sources={p.label: p.provenance for p in [*archives, local, today]},
        results=results,
    )


def main():
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--save", action="store_true")
    mode.add_argument("--verify")
    mode.add_argument("--history", action="store_true")
    args = parser.parse_args()
    raw = SnapshotStore(pairs.LOCAL)
    today = pairs.source_pair(raw, pairs.TODAY, "dec27")
    if args.history:
        result = history(today, list(pairs.retained()), pairs.source_pair(raw, pairs.DEC5, "dec05"))
    else:
        result = prospective(today, SnapshotStore(STORE), expected=args.verify)
    print(json_bytes(result).decode(), end="")


if __name__ == "__main__":
    main()
