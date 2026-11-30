"""Offline fixed-design validation; no NFL, archive or publication command."""

import argparse
import json
from pathlib import Path
import socket
import sys

import numpy as np

from nfl_value.coarse_control_study import kernel_hash
from nfl_value.ingest_cli import committed_revision
from nfl_value.ingestion import json_bytes
from nfl_value.powered_reference import (
    EvidenceStore,
    build,
    forbid_network,
    read_manifest,
    validated_batches,
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument(
        "--plan", type=Path, default=Path("config/powered-reference-validation-v1.json")
    )
    parser.add_argument("--workers", type=int)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build")
    sub.add_parser("replay").add_argument("report_id")
    sub.add_parser("verify").add_argument("report_id")
    args = parser.parse_args(argv)
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    output = EvidenceStore(args.store, compare=args.command == "replay")
    try:
        source, expected = kernel_hash(), None
        if args.command in ("replay", "verify"):
            expected = read_manifest(output, args.report_id)
            if args.command == "verify":
                for entry, _case in validated_batches(output, args.report_id):
                    print(
                        f"verified case {entry['target']} batch {entry['batch']}",
                        file=sys.stderr,
                        flush=True,
                    )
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
                raise ValueError(
                    "build requires a new dedicated evidence directory; preserve existing work"
                )
            plan, revision = json.loads(args.plan.read_text()), committed_revision()
        rid, manifest, timings = build(
            output,
            plan,
            revision,
            source,
            workers=args.workers,
            progress=lambda s: print(s, file=sys.stderr, flush=True),
        )
        if expected is not None and (
            rid != args.report_id or json_bytes(manifest) != json_bytes(expected)
        ):
            raise ValueError("full powered validation failed exact reconstruction")
        print(
            json.dumps(
                dict(
                    report_id=rid,
                    known_answer_validation_passed=manifest["known_answer_validation_passed"],
                    exact_reconstruction=expected is not None,
                    numerical_certified=False,
                    ranking_ready=False,
                    timings=timings,
                ),
                indent=2,
            )
        )
        return 0
    except (ValueError, OSError, KeyError, TypeError, np.linalg.LinAlgError) as exc:
        print(f"Powered validation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
