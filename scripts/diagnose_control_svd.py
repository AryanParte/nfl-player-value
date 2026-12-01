"""Reconstruct either consumed SVD failure and compare independent LAPACK drivers."""

import argparse
import json
from unittest.mock import patch

import numpy as np
from scipy import linalg

from nfl_value.control_variates import fit_control
from nfl_value.conditional_cli import environment
from nfl_value.ingestion import SnapshotStore, sha256
from nfl_value.mode_preflight import fitting_plan, inputs, restore_proposal, validate_plan

FAILURES = {6: 24, 11: 20}


def diagnose(store, report_id, index):
    manifest = json.loads(store.read(report_id, manifest=True))
    plan = manifest["plan"]
    validate_plan(plan)
    if manifest["environment"] != environment({"plan_version": 2}):
        raise ValueError("consumed diagnostic requires the recorded numerical environment")
    entries = [e for e in manifest["cases"] if e["arm"] == "candidate" and e["target"] == index]
    if len(entries) != 1:
        raise ValueError("one consumed case required")
    case = json.loads(store.read(entries[0]["object"]))
    record = case["records"][FAILURES[index]]
    if record["status"] != "failed" or record.get("error") != "SVD did not converge":
        raise ValueError("consumed failure differs")
    target, initial, truth = inputs(plan)[index]
    sampling = restore_proposal(record["geometry"], initial, fitting_plan(plan, "candidate"))
    fine = target.integrand({k: np.array(v) for k, v in truth.items()})

    def coarse(x, q):
        return fine(x, q) * (1 + plan["known_surrogate_amplitude"] * np.sin(x.sum(axis=1))[:, None])

    original, matrices = np.linalg.svd, []

    def capture(a, **kwargs):
        matrices.append(a.copy())
        return original(a, **kwargs)

    report = dict(
        parent_report=report_id,
        parent_producer=manifest["code_revision"],
        case=index,
        trial=FAILURES[index],
        matrices=[],
        purpose="consumed linear-algebra diagnosis, not numerical coverage or admission",
    )
    try:
        with patch("numpy.linalg.svd", capture):
            fit_control(
                coarse,
                sampling,
                entropy=[plan["base_seed"], 0, index, FAILURES[index], 2],
                nodes=plan["training_nodes"],
                relative_ridge=plan["relative_ridge"],
                endpoint_settings=plan["endpoint_control"],
            )
        report["reproduced_error"] = None
    except np.linalg.LinAlgError as exc:
        report["reproduced_error"] = str(exc)
    for a in matrices:
        item = dict(
            shape=list(a.shape),
            finite=bool(np.isfinite(a).all()),
            max_abs=float(np.max(np.abs(a))),
            sha256=sha256(a.astype("<f8").tobytes()),
            references={},
        )
        for driver in ("gesdd", "gesvd"):
            try:
                u, s, vt = linalg.svd(a, full_matrices=False, lapack_driver=driver)
                item["references"][driver] = dict(
                    complete=True,
                    singular_max=float(s[0]),
                    singular_min=float(s[-1]),
                    relative_reconstruction=float(linalg.norm((u * s) @ vt - a) / linalg.norm(a)),
                    left_orthogonality=float(linalg.norm(u.T @ u - np.eye(len(s)))),
                    right_orthogonality=float(linalg.norm(vt @ vt.T - np.eye(len(s)))),
                )
            except np.linalg.LinAlgError as exc:
                item["references"][driver] = dict(complete=False, error=str(exc))
        report["matrices"].append(item)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store")
    parser.add_argument("report_id")
    parser.add_argument("case", type=int, choices=sorted(FAILURES))
    args = parser.parse_args()
    print(
        json.dumps(
            diagnose(SnapshotStore(args.store), args.report_id, args.case),
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
