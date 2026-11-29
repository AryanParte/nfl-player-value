"""Complete, bounded-memory confirmation diagnostics; never a new acceptance gate."""

import argparse
from collections import Counter
import json
from pathlib import Path
import socket

from scipy.stats import binomtest

from analyze_mode_preflight import HELPERS, case_summary
from nfl_value.confirmation_study import read_manifest, validated_cases
from nfl_value.ingestion import SnapshotStore
from nfl_value.mode_preflight import inputs


def coverage_intervals(records):
    complete = [r for r in records if r["status"] == "complete"]
    n = len(records)
    if not n:
        raise ValueError("nonempty requested denominator required")
    joint = sum(r["simultaneous_covered"] for r in complete)
    marginal = [sum(r["marginal_covered"][j] for r in complete) for j in range(7)]

    def interval(k):
        bounds = binomtest(k, n).proportion_ci(confidence_level=0.95, method="exact")
        return dict(successes=k, requested=n, fraction=k / n, low=bounds.low, high=bounds.high)

    return dict(
        joint=interval(joint),
        marginal=[interval(k) for k in marginal],
        all_trials_attempted=all(r["status"] != "unattempted" for r in records),
        caveat="Pointwise exact 95% binomial intervals, not simultaneous intervals or new gates; incomplete attempts count as noncoverage. Binomial interpretation assumes independent identically distributed attempts; overall-budget censoring violates that assumption, so intervals with unattempted trials are descriptive only. Fixed known targets, not football calibration.",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store", type=Path)
    parser.add_argument("report_id")
    parser.add_argument("--reconstruction", type=Path)
    args = parser.parse_args()

    def forbidden(*_args, **_kwargs):
        raise OSError("network disabled for confirmation analysis")

    socket.socket = socket.create_connection = socket.getaddrinfo = forbidden
    output = SnapshotStore(args.store)
    manifest = read_manifest(output, args.report_id)
    fixtures = inputs(manifest["plan"])
    audit = dict(
        report_id=args.report_id,
        manifest=manifest,
        screen_passed=manifest["screen_passed"],
        numerical_certified=False,
        ranking_ready=False,
        cases={},
    )
    # Exhaustion verifies the global flag; don't report a partial iterator as valid.
    for c in validated_cases(output, args.report_id):
        target, initial, _ = fixtures[c["target"]]
        summary = case_summary(c, manifest["plan"], target, initial)
        summary["coverage_intervals"] = coverage_intervals(c["records"])
        summary["solver_counts"] = dict(
            Counter(
                r.get("fit", {}).get("control_svd", {}).get("driver", "unavailable")
                for r in c["records"]
            )
        )
        summary["target_calls"] = sum(r.get("work", {}).get("total", 0) for r in c["records"])
        summary["cohort"] = (
            "new_geometry"
            if c["target"] in manifest["plan"]["new_geometry_targets"]
            else "consumed_geometry_fresh_randomization"
        )
        audit["cases"][str(c["target"])] = summary
    if args.reconstruction:
        replica = SnapshotStore(args.reconstruction)
        for _case in validated_cases(replica, args.report_id):
            pass
        audit["independent_reconstruction_identical"] = HELPERS["verify_reconstruction"](
            output, replica
        )
    print(json.dumps(audit, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
