"""Offline source-bound archive comparison; no fitting update or score publication."""

import argparse
import json
from pathlib import Path
import socket
import sys

import numpy as np

from archived_reference import build, read_result
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import EvidenceStore, forbid_network


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument(
        "--plan", type=Path, default=Path("config/archived-powered-reference-v3.json")
    )
    parser.add_argument("--workers", type=int)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("replay").add_argument("report_id")
    sub.add_parser("verify").add_argument("report_id")
    args = parser.parse_args(argv)
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    output = EvidenceStore(args.store, compare=args.command == "replay")
    progress = lambda s: print(s, file=sys.stderr, flush=True)
    try:
        expected = None
        if args.command in ("replay", "verify"):
            expected = read_result(output, args.report_id)
            if args.command == "verify":
                print(
                    json.dumps(
                        dict(
                            report_id=args.report_id,
                            semantic_verification=True,
                            ranking_ready=False,
                        )
                    )
                )
                return 0
            plan, revision = expected["plan"], expected["code_revision"]
        else:
            if args.store.exists() and any(args.store.iterdir()):
                raise ValueError("build requires a new dedicated store; preserve existing work")
            plan, revision = json.loads(args.plan.read_text()), committed_revision()
        rid, m, timings = build(output, plan, revision, workers=args.workers, progress=progress)
        if expected is not None and (
            rid != args.report_id or json_bytes(m) != json_bytes(expected)
        ):
            raise ValueError("archived comparison did not reproduce exactly")
        print(
            json.dumps(
                dict(
                    report_id=rid,
                    archived_agreement_passed=m["archived_agreement_passed"],
                    decisions=m["decisions"],
                    exact_reconstruction=expected is not None,
                    calibration_completed=False,
                    ranking_ready=False,
                    timings=timings,
                ),
                indent=2,
            )
        )
        return 0
    except (ValueError, OSError, KeyError, TypeError, np.linalg.LinAlgError) as exc:
        print(f"Archived comparison failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
