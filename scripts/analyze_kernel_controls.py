"""Describe approximation capacity and independent residuals without selecting a repair."""

import argparse
import json
import socket

from nfl_value.ingestion import json_bytes, sha256
from nfl_value.powered_reference import EvidenceStore, forbid_network
from scripts.analyze_amortized_controls import diagnose_rows
from scripts.kernel_study import read_result


def analyze(store, digest):
    m, rows = read_result(store, digest)
    return dict(
        report_id=digest,
        decision=m["decision"],
        source_sha256=m["source_sha256"],
        summaries=m["summaries"],
        cases={i: diagnose_rows(rs) for i, rs in rows.items()},
        requested=sum(len(rs) for rs in rows.values()),
        target_evaluations=sum(
            r.get("work", {}).get("total", 0) for rs in rows.values() for r in rs
        ),
        stored_files=sum(1 for p in store.root.rglob("*") if p.is_file()),
        stored_bytes=sum(p.stat().st_size for p in store.root.rglob("*") if p.is_file()),
        numerical_certified=False,
        ranking_ready=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    parser.add_argument("digest")
    args = parser.parse_args()
    socket.socket = socket.create_connection = socket.getaddrinfo = forbid_network
    result = analyze(EvidenceStore(args.store), args.digest)
    print(json.dumps({**result, "analysis_payload_sha256": sha256(json_bytes(result))}, indent=2))


if __name__ == "__main__":
    main()
