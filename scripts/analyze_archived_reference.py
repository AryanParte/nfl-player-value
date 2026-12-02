"""Revalidate the complete archive and retain every functional failure diagnosis."""

import argparse
import json
import socket

import numpy as np

from archived_reference import read_result
from nfl_value.powered_reference import EvidenceStore, forbid_network


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("store")
    parser.add_argument("report_id")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    store = EvidenceStore(args.store, compare=True)
    m = read_result(store, args.report_id)
    cases = {}
    for name in m["plan"]["cases"]:
        r = json.loads(store.read(m["objects"][name]))
        detail = {
            k: r[k]
            for k in (
                "status",
                "numerical_valid",
                "ranking_ready",
                "contrasts",
                "shifts",
                "anchors",
                "contrast_labels",
                "entropy",
                "primary_qmc_valid",
                "response_sha256",
                "work",
                "target_evaluations",
                "log_target_cache_hits",
            )
        }
        detail.update(error=r.get("error"), budget_exhausted=r.get("budget_exhausted", False))
        if "geometry" in r:
            detail["geometry"] = r["geometry"]
        detail["fit_trace"] = r["fit_trace"]
        detail["density_scale"] = r.get("density_scale")
        if r["status"] == "complete":
            detail.update(
                checks=r["reference"]["checks"],
                diagnosis=r["diagnosis"],
                simultaneous_critical=r["reference"]["simultaneous_critical"],
                functional_width=len(r["reference"]["bounds"]["estimate"]),
                allocation=r["components"]["allocation"],
                solver=r["fit"].get("control_svd"),
                plain_status=r["plain_reference"]["status"],
                plain_checks=r["plain_reference"].get("reference", {}).get("checks"),
            )
            detail["worst_contrasts"] = {
                shift: {
                    quantity: r["contrast_labels"][stats["worst_contrast_index"]]
                    for quantity, stats in quantities.items()
                    if isinstance(stats, dict)
                }
                for shift, quantities in r["diagnosis"].items()
            }
            base = np.asarray(r["coarse"], float)
            correction = np.asarray(r["correction"], float)
            detail["maximum_absolute_correction"] = float(np.max(np.abs(correction)))
            width = 1 + 3 * r["contrasts"]
            detail["relative_mass_correction_by_shift"] = {
                str(shift): float(
                    np.max(np.abs(correction[:, k * width])) / np.mean(base[:, k * width])
                )
                for k, shift in enumerate(r["shifts"])
            }
        cases[name] = detail
    print(
        json.dumps(
            dict(
                report_id=args.report_id,
                manifest=m,
                cases=cases,
                scope="consumed_numerical_comparison_not_fresh_player_calibration",
                ranking_ready=False,
            ),
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
