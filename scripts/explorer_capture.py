"""One-shot Explorer build adapter for GitHub release metadata.

Keep the study-pinned nfl_value package byte-identical. The underlying
capture still verifies each asset, receipt, license and source contract.
"""

from datetime import datetime, timezone
import os
import re
import sys
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from nfl_value import production_cli
from nfl_value.ingestion import Download, _Redirects, fetch_public
from nfl_value.sources import source_spec


def fetch_release(spec, max_bytes, token):
    """Request only an exact metadata endpoint. Never forward credentials."""
    if (
        spec.kind not in {"pbp", "schedules", "depth_charts", "rosters"}
        or spec != source_spec(spec.kind, 2026)
        or not re.fullmatch(r"[!-~]+", token)
        or type(max_bytes) is not int
        or not 0 < max_bytes <= 4 * 1024 * 1024
    ):
        raise ValueError("invalid release metadata request")
    request = Request(
        spec.metadata_url,
        headers={"User-Agent": "nfl-player-value/0.1 source audit", "Accept-Encoding": "identity"},
    )
    request.add_unredirected_header("Authorization", "Bearer " + token)
    with build_opener(_Redirects()).open(request, timeout=60) as response:
        if response.url != spec.metadata_url:
            raise ValueError("unexpected release metadata location")
        body = response.read(max_bytes + 1)
        if len(body) > max_bytes:
            raise ValueError("release metadata exceeds size limit")
        headers = {
            k: response.headers[k]
            for k in ("ETag", "Last-Modified", "Content-Type")
            if k in response.headers
        }
    return Download(body, datetime.now(timezone.utc).isoformat(), headers)


def source_fetch(spec, token):
    stages = {
        spec.metadata_url: "metadata",
        spec.download_url: "asset",
        spec.license_url: "license",
    }

    def fetch(url, max_bytes):
        stage = stages.get(url, "source")
        try:
            if token and stage == "metadata":
                return fetch_release(spec, max_bytes, token)
            return fetch_public(url, max_bytes)
        except HTTPError as exc:
            # Do not emit the signed URL, response body, headers or raw reason.
            remaining = exc.headers.get("X-RateLimit-Remaining") if exc.headers else None
            exc.close()
            exhausted = " (rate limit exhausted)" if remaining == "0" else ""
            raise OSError(f"{spec.kind} {stage} HTTP {exc.code}{exhausted}") from None

    return fetch


def main(argv):
    # Remove before the CLI invokes git or any downstream build subprocess.
    token = os.environ.pop("EXPLORER_METADATA_TOKEN", None)
    original = production_cli.capture

    def capture(store, spec, *, code_revision):
        return original(store, spec, code_revision=code_revision, fetch=source_fetch(spec, token))

    # This single-use CLI has no concurrent callers. Bind only its local capture
    # reference until build returns. Do not modify global ingestion defaults.
    production_cli.capture = capture
    try:
        return production_cli.main(["build", *argv])
    finally:
        production_cli.capture = original


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
