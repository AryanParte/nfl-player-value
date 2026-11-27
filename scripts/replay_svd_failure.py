"""Three frozen consumed-failure controls, repeated offline; never certification."""

import argparse
import json
from pathlib import Path
import socket

import numpy as np

from nfl_value.coarse_control_study import kernel_hash, validate_point_fit
from nfl_value.coarse_work import execution_plan
from nfl_value.conditional_cli import environment
from nfl_value.component_allocation import validate_components
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import SnapshotStore, json_bytes, sha256
from nfl_value.mode_preflight import (
    fitting_plan,
    inputs,
    plain_assessment,
    restore_proposal,
    trial,
    validate_plan,
)
from nfl_value.two_level_reference import combine

PARENT_PRODUCER = "d013d13841c81dd2cbbbb6a50898841487e3671a"
PARENT_KERNEL = "2e627163a39b6a2c06bdec79a98f2e4374d7cc8a484fbb7ed1027cebb9b66eeb"
POLICY = "gesdd_then_verified_gesvd_v1"


def run(parent, parent_report, output):
    if parent.root.resolve() == output.root.resolve():
        raise ValueError("solver controls require a separate store; preserve the original study")
    base = json.loads(Path("config/coarse-work-preflight-v1.json").read_text())
    validate_plan(base)
    manifest = json.loads(parent.read(parent_report, manifest=True))
    if (
        manifest["code_revision"] != PARENT_PRODUCER
        or manifest["kernel_sha256"] != PARENT_KERNEL
        or json_bytes(manifest["plan"]) != json_bytes(base)
        or manifest["nfl_data_used"] is not False
        or manifest["ranking_ready"] is not False
        or manifest["numerical_certified"] is not False
        or manifest["environment"] != environment({"plan_version": 2})
    ):
        raise ValueError("consumed parent differs from frozen solver recovery")
    # The complete parent was semantically verified under its recorded producer.
    # Hash-read it here; do not falsely load it under the repaired numerical kernel.
    originals = {}
    for arm in ("candidate", "double", "quadruple"):
        entries = [e for e in manifest["cases"] if e["arm"] == arm and e["target"] == 6]
        if len(entries) != 1:
            raise ValueError("one original case per budget required")
        case = json.loads(parent.read(entries[0]["object"]))
        r = case["records"][24]
        if r["trial"] != 24 or r["status"] != "failed" or r.get("error") != "SVD did not converge":
            raise ValueError("original fitting failure identity differs")
        originals[arm] = r
    source, revision = kernel_hash(), committed_revision()
    plan = {**base, "control_svd_policy": POLICY}
    target, initial, truth = inputs(base)[6]
    repetitions = []
    for _ in range(2):
        records = []
        for arm, domain in (("candidate", 0), ("double", 7), ("quadruple", 8)):
            entropy = [base["base_seed"], domain, 6, 24]
            r = dict(
                arm=arm, target=6, trial=24, **trial(target, initial, truth, plan, entropy, arm)
            )
            if r.get("geometry_sha256") != originals[arm]["geometry_sha256"]:
                raise ValueError("repair changed the fitted probability proposal")
            if "fit" in r:
                sampling = restore_proposal(r["geometry"], initial, fitting_plan(plan, arm))
                effective = execution_plan(plan, arm)
                fitting_entropy = [base["base_seed"], 0, 6, 24]
                validate_point_fit(
                    r["fit"],
                    sampling,
                    [*fitting_entropy, 2],
                    effective,
                    9,
                    endpoint_settings=plan["endpoint_control"],
                )
                validate_components(r, sampling, entropy, fitting_entropy, effective, True)
                assessment = plain_assessment(combine(r["coarse"], r["correction"]), plan)
                if any(json_bytes(r.get(k)) != json_bytes(v) for k, v in assessment.items()):
                    raise ValueError("repair assessment does not reconstruct")
            records.append(r)
        repetitions.append(records)
    if json_bytes(repetitions[0]) != json_bytes(repetitions[1]):
        raise ValueError("consumed solver repair is not exactly reproducible")
    if kernel_hash() != source:
        raise ValueError("numerical source changed during solver recovery")
    report = dict(
        experiment="svd-repair-consumed-controls-v1",
        parent_report=parent_report,
        parent_producer=PARENT_PRODUCER,
        base_plan_sha256=sha256(json_bytes(base)),
        code_revision=revision,
        kernel_sha256=source,
        control_svd_policy=POLICY,
        environment=environment({"plan_version": 2}),
        target=6,
        trial=24,
        requested=3,
        identical_offline_repetitions=2,
        objects=[dict(arm=r["arm"], object=output.put(json_bytes(r))) for r in repetitions[0]],
        summary=[
            {
                k: r.get(k)
                for k in (
                    "arm",
                    "status",
                    "error",
                    "precision_passed",
                    "simultaneous_covered",
                    "work",
                )
            }
            for r in repetitions[0]
        ],
        numerical_certified=False,
        ranking_ready=False,
        fresh_validation=False,
        replaces_parent_decision=False,
        nfl_data_used=False,
    )
    return output.put(json_bytes(report), manifest=True), report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-store", required=True, type=Path)
    parser.add_argument("--parent-report", required=True)
    parser.add_argument("--store", required=True, type=Path)
    args = parser.parse_args()

    def forbidden(*_args, **_kwargs):
        raise OSError("network disabled for consumed solver controls")

    socket.socket = socket.create_connection = socket.getaddrinfo = forbidden
    try:
        rid, report = run(
            SnapshotStore(args.parent_store), args.parent_report, SnapshotStore(args.store)
        )
        print(json.dumps(dict(report_id=rid, **report), indent=2, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError, np.linalg.LinAlgError) as exc:
        parser.exit(1, f"Solver recovery failed: {exc}\n")


if __name__ == "__main__":
    main()
