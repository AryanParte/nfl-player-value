"""Coverage of other-QB evidence, with no performance outcomes or model refit."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import socket
from statistics import median

from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts import pregame_pairs, qb_credit_inputs as inputs
from scripts.qb_team_signal import REFERENCE

DESIGN = "37527a345893d832423ff07f0411e756e99dd6305f8c5061c57bb6b7911ed2aa"


def support(cells):
    team = defaultdict(list)
    for p, t, _, g, n in cells:
        year, week, _, _ = g.split("_")
        if year != "2026" or not 1 <= int(week) <= 16 or type(n) is not int or n <= 0:
            raise ValueError("out of scope workload")
        team[t].append((p, g, int(week), n))
    report = {}
    for view in ("all", "different_game", "earlier_week"):
        answers = []
        by_qb = defaultdict(list)
        for games in team.values():
            for p, g, w, n in games:
                peers = [
                    (q, h, k)
                    for q, h, v, k in games
                    if q != p
                    and (
                        view == "all"
                        or (view == "different_game" and g != h)
                        or (view == "earlier_week" and v < w)
                    )
                ]
                by_qb[p].append(bool(peers))
                answers.append(
                    (
                        n,
                        sum(k for _, _, k in peers),
                        len({h for _, h, _ in peers}),
                        len({q for q, _, _ in peers}),
                    )
                )

        def summarize(j, minimum):
            workloads = [r[0] for r in answers if r[j] >= minimum]
            return dict(cells=len(workloads), plays=sum(workloads))

        def distribution(j):
            values = [a[j] for a in answers]
            return dict(minimum=min(values), median=median(values), maximum=max(values))

        if len(answers) != len(cells) or sum(r[0] for r in answers) != sum(r[-1] for r in cells):
            raise ValueError("lost focal exposure")
        classes = Counter("all" if all(x) else "some" if any(x) else "none" for x in by_qb.values())
        report[view] = dict(
            supported=summarize(1, 1),
            survives_any_one_game=summarize(2, 2),
            survives_any_one_qb=summarize(3, 2),
            focal_qbs={k: classes[k] for k in ("none", "some", "all")},
            comparison_plays=distribution(1),
            comparison_games=distribution(2),
            comparison_qbs=distribution(3),
        )
    return report


def run():
    inputs.pinned("docs/QB_TEAM_HISTORY_DESIGN.md", DESIGN)
    evidence = json.loads(inputs.pinned("docs/audits/2027-01-01-qb-credit.json", REFERENCE))
    cells, weights = inputs.recover(SnapshotStore(pregame_pairs.LOCAL))
    if sha256(json_bytes(dict(cells=cells, weights=weights))) != evidence["structure"]["sha256"]:
        raise ValueError("wrong workload")
    return dict(
        kind="qb-team-history-v1",
        design_sha256=DESIGN,
        credit_sha256=REFERENCE,
        code_sha256=sha256(Path(__file__).read_bytes()),
        cells=len(cells),
        plays=sum(r[-1] for r in cells),
        views=support(cells),
        retrospective=True,
        qualification_granted=False,
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
