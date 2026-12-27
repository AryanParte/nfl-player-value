"""Optional online acquisition of the seven public pinned launch archives."""

from pathlib import Path
import re

from nfl_value.ingestion import SnapshotStore, fetch_public, json_bytes, sha256
from scripts.qb_allocation_study import pinned

DESIGN = "docs/PREGAME_LOCK_DESIGN.md"
PIN = "5205734a0ccdca2c32add47145f1982efd4ef40a79e0ef31edb4108a399ae9f5"
URL = "https://github.com/AryanParte/nfl-player-value/releases/download/"
ARCHIVES = Path("data/derived/pregame-releases")


def releases():
    design = pinned(DESIGN, PIN).decode()
    records = re.findall(r"^\| (\S+) \| `([0-9a-f]{64})` \|$", design, re.M)
    if len(records) != 7 or len(dict(records)) != 7:
        raise ValueError("frozen release list changed")
    return records


def acquire(store, digest):
    url = URL + f"explorer-2026-{digest}/{digest}.zip"
    try:
        store.read(digest)
    except FileNotFoundError:
        response = fetch_public(url)
        if sha256(response.body) != digest:
            raise ValueError("archive does not match release pin")
        # Save the download record first. Never refresh an existing object in place.
        receipt = store.put(
            json_bytes(
                dict(
                    url=url, fetched_at=response.fetched_at, sha256=digest, bytes=len(response.body)
                )
            ),
            manifest=True,
        )
        store.put(response.body)
        return receipt
    return "already verified"


if __name__ == "__main__":
    for _, digest in releases():
        print(digest, acquire(SnapshotStore(ARCHIVES), digest), flush=True)
