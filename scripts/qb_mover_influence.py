"""Reconcile reversals on the consumed 2026 predictions without changing the study."""

from collections import Counter
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import forbid_network
from scripts import qb_mover_data as data
from scripts import qb_mover_study as study

DESIGN = "28d5c58e2cf1cff96e3feae20975373e95ab7cf3490eabb8d00ef8bdb6f653f2"
RESULT = "85b3cbfa26d3387db0c2eb1e6211451d94306ec6fde7e20ab74becfa6e9241b2"


def named(values):
    return dict(zip(study.PRIMARY, map(float, values), strict=True))


def trace(rows, labels, prior, report):
    """Recompute losses using per-play weights and masks, independent of study.deletions."""
    qb = np.array([r.qb for r in rows])
    axes = dict(
        qb=qb,
        destination=np.array([r.destination for r in rows]),
        game=np.array([r.game for r in rows]),
        block=np.array([labels[p] for p in qb]),
    )
    gaps = np.array(
        [
            [r.error_squared["joint"] - r.error_squared[a] for a in ("team", "without_qb")]
            for r in rows
        ]
    )

    def weights(players):
        unique, index, counts = np.unique(players, return_inverse=True, return_counts=True)
        return 1 / (len(unique) * counts[index])

    w = weights(qb)
    equal = w @ gaps
    pooled = gaps.mean(axis=0)
    original = report["strata"]["mover"]
    for j, (key, arm) in enumerate(zip(study.PRIMARY, ("team", "without_qb"), strict=True)):
        study.check(equal[j], original["equal_qb_mse_delta"][key])
        rmse = original["pooled_rmse"]
        study.check(pooled[j], rmse["joint"] ** 2 - rmse[arm] ** 2)

    reversals = {}
    masks = []
    for name, ids in axes.items():
        expected = report["delete_one"][name]
        units = np.unique(ids)
        retained, omitted = [], []
        shared = 0
        for unit in units:
            remove = ids == unit
            if remove.all():
                continue
            delta = weights(qb[~remove]) @ gaps[~remove]
            retained.append(delta)
            if (delta >= 0).any():
                masks.append(remove)
                shared += int((delta >= 0).all())
                omitted.append(
                    dict(
                        plays=int(remove.sum()),
                        affected=len(set(qb[remove])),
                        removed=len(set(qb[remove]) - set(qb[~remove])),
                        remaining_delta=named(delta),
                    )
                )
        empty = len(units) - len(retained)
        if (len(units), empty) != (expected["units"], expected["empty"]):
            raise ValueError("deletion inventory mismatch")
        for j, key in enumerate(study.PRIMARY):
            ref = expected[key]
            if not retained and ref is None:
                continue
            values = np.array([r[j] for r in retained])
            study.check(values.min(), ref["minimum"])
            study.check(values.max(), ref["maximum"])
            study.check((values >= 0).sum(), ref["nonnegative"])
        reversals[name] = dict(shared=shared, empty=empty, omitted=omitted)

    common = np.logical_and.reduce(masks) if masks else np.zeros(len(qb), dtype=bool)
    players = np.unique(qb[common])
    # Include all plays for each intersecting player when explaining the weighting gap.
    involved = np.isin(qb, players)
    terms = (w - 1 / len(qb))[:, None] * gaps
    inside, outside = terms[involved].sum(axis=0), terms[~involved].sum(axis=0)
    for a, b in zip(inside + outside, equal - pooled, strict=True):
        study.check(a, b)
    return dict(
        reversals=reversals,
        common=dict(
            plays=int(common.sum()),
            qbs=len(players),
            games=len(set(axes["game"][common])),
            destinations=len(set(axes["destination"][common])),
            workloads=sorted([prior[p], int((qb == p).sum())] for p in players),
        ),
        equal=named(equal),
        pooled=named(pooled),
        weighting_gap=dict(intersection_qbs=named(inside), others=named(outside)),
    )


def run():
    data.pinned("docs/QB_MOVER_INFLUENCE_DESIGN.md", DESIGN)
    result = json.loads(data.pinned("docs/audits/2026-12-31-qb-mover-prediction.json", RESULT))
    report = result["windows"]["2026"]
    plan = json.loads(data.pinned("config/qb-recovery-v1.json", study.RECOVERY))
    counts, windows = data.run()
    if sha256(json_bytes(counts)) != result["counts_sha256"]:
        raise ValueError("changed cohort")
    train, test, strata, labels = windows[2026]
    forecasts = {}
    for variant in ("joint", "team"):
        forecasts[variant], info = study.forecast(train, test, variant, plan, set(strata["unseen"]))
        if info != report["fits"][variant]:
            raise ValueError("model or prediction replay mismatch")
    rows = [
        study.paired(test[i], forecasts["team"][i], forecasts["joint"][i]) for i in strata["mover"]
    ]
    return dict(
        kind="qb-mover-influence-v1",
        design_sha256=DESIGN,
        prediction_sha256=RESULT,
        code_sha256=sha256(Path(__file__).read_bytes()),
        diagnostic=trace(rows, labels, Counter(r["qb"] for r in train), report),
        ranking_ready=False,
    )


if __name__ == "__main__":
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    print(json_bytes(run()).decode(), end="")
