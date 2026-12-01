"""Stream a single frozen confirmation through existing case/block contracts."""

import json
from time import perf_counter

from nfl_value.coarse_control_study import kernel_hash
from nfl_value.conditional_cli import environment
from nfl_value.ingestion import json_bytes, sha256
from nfl_value.mode_preflight import (
    arms,
    experiment_kind,
    inputs,
    repaired_work_plan,
    summarize,
    trial,
    validate_case,
    validate_plan,
)
from nfl_value.study_blocks import put_case, read_case
from nfl_value.two_level_reference import sampling_hash


def require_plan(plan):
    validate_plan(plan)
    if not repaired_work_plan(plan) or any(ids for arm, ids in arms(plan) if arm != "candidate"):
        raise ValueError("one frozen repaired confirmation candidate required")


def manifest_header(plan, revision, source):
    return dict(
        experiment=experiment_kind(plan),
        plan=plan,
        plan_sha256=sha256(json_bytes(plan)),
        code_revision=revision,
        kernel_sha256=source,
        environment=environment({"plan_version": 2}),
        numerical_certified=False,
        ranking_ready=False,
        nfl_data_used=False,
    )


def read_manifest(output, report_id):
    m = json.loads(output.read(report_id, manifest=True))
    require_plan(m["plan"])
    expected = manifest_header(m["plan"], m["code_revision"], kernel_hash())
    if (
        set(m) != set(expected) | {"cases", "screen_passed"}
        or any(json_bytes(m[k]) != json_bytes(v) for k, v in expected.items())
        or type(m["screen_passed"]) is not bool
        or not isinstance(m["code_revision"], str)
        or not m["code_revision"]
        or not isinstance(m["cases"], list)
        or any(set(e) != {"arm", "target", "object"} for e in m["cases"])
        or [(e["arm"], e["target"]) for e in m["cases"]]
        != [("candidate", i) for i in m["plan"]["known_targets"]]
    ):
        raise ValueError("confirmation manifest, source or complete case universe differs")
    return m


def validated_cases(output, report_id):
    """Consume the whole iterator: final exhaustion verifies the global decision."""
    m = read_manifest(output, report_id)
    fixtures, passed = inputs(m["plan"]), True
    for entry in m["cases"]:
        c = read_case(output, entry["object"])
        if c["arm"] != entry["arm"] or c["target"] != entry["target"]:
            raise ValueError("confirmation case index differs")
        target, initial, truth = fixtures[c["target"]]
        validate_case(c, initial, truth, m["plan"], target=target)
        passed = passed and c["decision"]["screen_passed"]
        yield c
    if m["screen_passed"] is not passed:
        raise ValueError("confirmation global decision does not reconstruct")


def build(output, plan, revision, source, progress=lambda _: None):
    require_plan(plan)
    if kernel_hash() != source:
        raise ValueError("confirmation source differs before execution")
    fixtures, index, timings, elapsed, passed = inputs(plan), [], {}, 0.0, True
    for i in plan["known_targets"]:
        target, initial, truth = fixtures[i]
        records, begin = [], perf_counter()
        for j in range(plan["trials"]):
            entropy = [plan["base_seed"], 0, i, j]
            r = (
                dict(
                    status="unattempted",
                    entropy=entropy,
                    error="overall preflight time exhausted",
                )
                if elapsed + perf_counter() - begin > plan["maximum_seconds_total"]
                else trial(target, initial, truth, plan, entropy, "candidate")
            )
            records.append(dict(trial=j, **r))
            if (j + 1) % 16 == 0:
                progress(f"candidate-{i}: {j + 1}/{plan['trials']}")
        seconds = perf_counter() - begin
        elapsed += seconds
        # Semantic verification and storage are outside the frozen trial-loop cap.
        case = dict(
            arm="candidate",
            target=i,
            truth=truth,
            initial_sampling_sha256=sampling_hash(initial),
            records=records,
            decision=summarize(records, plan),
        )
        validate_case(case, initial, truth, plan, target=target)
        index.append(dict(arm="candidate", target=i, object=put_case(output, case)))
        timings[f"candidate-{i}"] = seconds
        passed = passed and case["decision"]["screen_passed"]
        progress(f"candidate-{i}: {json.dumps(case['decision'], sort_keys=True)}")
        del case, records
    if kernel_hash() != source:
        raise ValueError("numerical source changed during confirmation")
    manifest = dict(manifest_header(plan, revision, source), cases=index, screen_passed=passed)
    return output.put(json_bytes(manifest), manifest=True), manifest, timings
