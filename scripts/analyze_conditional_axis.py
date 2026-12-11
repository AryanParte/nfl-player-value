"""Read-only diagnosis of every frozen conditional profile, without reselection."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from nfl_value.powered_reference import EvidenceStore
from scripts.conditional_axis_study import CONFIG, read_result


def coordinate(index, n=8, blocks=3):
    width = blocks * (1 + 4 * n)
    channel, index = divmod(index, width)
    if index >= blocks * (1 + 3 * n):
        block, column = divmod(index - blocks * (1 + 3 * n), n)
        kind = "wrong_endpoint"
    else:
        block, local = divmod(index, 1 + 3 * n)
        if local == 0:
            kind, column = "mass", None
        else:
            group, column = divmod(local - 1, n)
            kind = ("mean", "low_cdf", "high_cdf")[group]
    return dict(
        channel=("plain", "controlled")[channel], prior=block, functional=kind, contrast=column
    )


def diagnose(manifest, rows, plan):
    output = dict(summary=manifest["summary"], work=manifest["work"], cases=[])
    for case in manifest["cases"]:
        selected = [r for r in rows if r["target"] == case["target"]]
        item = dict(
            target=case["target"],
            work_projection=case["work_projection"],
            setup_work=case["setup_work"],
            rules={},
            unverified_references=[
                {
                    "component": r["component"],
                    "profile": r["profile"],
                    "maximum_disagreement": r["assessment"].get("maximum_reference_disagreement"),
                    "reported_relative_errors": r["assessment"].get("reference_relative_errors"),
                }
                for r in selected
                if not r["assessment"]["reference_verified"]
            ],
            failures=[
                {k: r[k] for k in ("component", "profile", "status", "error") if k in r}
                for r in selected
                if r["status"] != "complete"
            ],
        )
        for order in plan["orders"]:
            counts, worst, component_passes, center_passes = Counter(), [], Counter(), 0
            plain_passes, controlled_passes = 0, 0
            core_passes = 0
            for row in selected:
                result = row["assessment"]["rules"][str(order)]
                component_passes[str(row["component"])] += int(result["passed"])
                if row["profile"] == 0:
                    center_passes += int(result["passed"])
                if "tolerance_ratio" not in result:
                    continue
                ratio = np.asarray(result["tolerance_ratio"])
                width = len(ratio) // 2
                reference_ok = row["assessment"]["reference_verified"]
                plain_passes += int(reference_ok and np.all(ratio[:width] <= 1))
                controlled_passes += int(reference_ok and np.all(ratio[width:] <= 1))
                core_passes += int(
                    reference_ok and np.all(ratio[[*range(75), *range(99, 174)]] <= 1)
                )
                if not reference_ok:
                    continue  # An unchecked reference cannot demonstrate the rule's error.
                for i in result["failing_coordinates"]:
                    meta = coordinate(i)
                    counts[f"{meta['channel']}:prior{meta['prior']}:{meta['functional']}"] += 1
                i = int(np.argmax(ratio))
                worst.append(
                    dict(
                        component=row["component"],
                        profile=row["profile"],
                        coordinate=coordinate(i),
                        tolerance_ratio=float(ratio[i]),
                        normalized_absolute_error=result["normalized_absolute_error"][i],
                        reference_verified=reference_ok,
                    )
                )
            item["rules"][str(order)] = dict(
                component_profiles_passed=dict(component_passes),
                center_profiles_passed=center_passes,
                plain_profiles_passed=plain_passes,
                controlled_profiles_passed=controlled_passes,
                profiles_passing_without_wrong_endpoints=core_passes,
                coordinate_failures=dict(sorted(counts.items())),
                worst_profiles=sorted(worst, key=lambda r: -r["tolerance_ratio"])[:10],
            )
        output["cases"].append(item)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    plan = json.loads(Path(CONFIG).read_bytes())
    manifest, rows = read_result(EvidenceStore(args.store), args.digest, plan)
    print(json.dumps(diagnose(manifest, rows, plan), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
