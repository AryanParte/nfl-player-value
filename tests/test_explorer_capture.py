"""Offline credential boundaries of the Explorer build adapter."""

from contextlib import redirect_stderr
from dataclasses import replace
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from nfl_value import production_cli
from nfl_value.ingestion import json_bytes
from nfl_value.sources import source_spec
from scripts.explorer_capture import main, source_fetch
from test_ingestion import REVISION


class ProductionSourceTests(unittest.TestCase):
    def test_only_the_four_release_metadata_requests_can_carry_credentials(self):
        token = "example_token"
        for kind in ("pbp", "schedules", "depth_charts", "rosters"):
            spec = source_spec(kind, 2026)
            fetch = source_fetch(spec, token)
            for url in (
                spec.metadata_url,
                spec.download_url,
                spec.license_url,
                spec.metadata_url + "?other=1",
            ):
                opener_path = (
                    "scripts.explorer_capture"
                    if url == spec.metadata_url
                    else "nfl_value.ingestion"
                )
                with self.subTest(url=url), patch(opener_path + ".build_opener") as opener:
                    response = BytesIO(b"body")
                    response.headers = {"Authorization": token, "ETag": "old"}
                    response.url = url
                    opener.return_value.open.return_value = response
                    out = fetch(url, 4)
                    self.assertEqual(out.headers, {"ETag": "old"})
                    req = opener.return_value.open.call_args.args[0]
                    self.assertEqual(
                        req.get_header("Authorization"),
                        "Bearer " + token if url == spec.metadata_url else None,
                    )
                    for redirect in (spec.metadata_url + "/other", spec.download_url):
                        forwarded = opener.call_args.args[0].redirect_request(
                            req, None, 302, "", {}, redirect
                        )
                        self.assertFalse(forwarded.has_header("Authorization"))
                    with self.assertRaises(ValueError):
                        opener.call_args.args[0].redirect_request(
                            req, None, 302, "", {}, "https://example.org/file"
                        )

    def test_public_capture_and_local_build_do_not_consume_ambient_credentials(self):
        spec = source_spec("pbp", 2026)
        with (
            patch.dict(os.environ, {"GH_TOKEN": "example_token", "GITHUB_TOKEN": "example_token"}),
            patch("scripts.explorer_capture.fetch_public") as public,
        ):
            source_fetch(spec, None)(spec.metadata_url, 32)
            public.assert_called_once_with(spec.metadata_url, 32)

    def test_token_does_not_reach_git_and_rate_limit_stops_before_publication(self):
        token = "example_token"
        error = HTTPError(
            "https://github.com/private?signature=secret",
            403,
            token,
            {"X-RateLimit-Remaining": "0"},
            None,
        )

        def revision():
            self.assertNotIn("EXPLORER_METADATA_TOKEN", os.environ)
            return REVISION

        with (
            TemporaryDirectory() as directory,
            patch.dict(os.environ, {"EXPLORER_METADATA_TOKEN": token}),
            patch("nfl_value.production_cli.committed_revision", side_effect=revision),
            patch("scripts.explorer_capture.fetch_release", side_effect=error) as metadata,
            patch(
                "scripts.explorer_capture.fetch_public",
                side_effect=AssertionError("unexpected retry"),
            ),
            redirect_stderr(StringIO()) as stream,
        ):
            workspace = Path(directory)
            (workspace / "previous.json").write_bytes(json_bytes({"explorer_report": "prior"}))
            output = workspace / "publish"
            original = production_cli.capture
            rc = main(["--workspace", directory, "--output", str(output)])
            self.assertIs(production_cli.capture, original)
            self.assertEqual(rc, 1)
            metadata.assert_called_once_with(source_spec("pbp", 2026), 4 * 1024 * 1024, token)
            self.assertEqual(
                stream.getvalue().strip(),
                "Explorer production step failed: pbp metadata HTTP 403 (rate limit exhausted)",
            )
            self.assertFalse(output.exists())
            self.assertFalse((workspace / "readiness.json").exists())
            self.assertEqual(
                json.loads((workspace / "previous.json").read_bytes()), {"explorer_report": "prior"}
            )

    def test_unregistered_release_is_rejected_before_authenticated_request(self):
        changed = replace(source_spec("pbp", 2026), tag="another-tag")
        with (
            patch("scripts.explorer_capture.build_opener") as opener,
            self.assertRaises(ValueError),
        ):
            source_fetch(changed, "example_token")(changed.metadata_url, 4)
        opener.assert_not_called()

    def test_invalid_token_never_opens_a_connection(self):
        spec = source_spec("schedules", 2026)
        with (
            patch("scripts.explorer_capture.build_opener") as opener,
            self.assertRaises(ValueError),
        ):
            source_fetch(spec, "bad\nheader")(spec.metadata_url, 4)
        opener.assert_not_called()

    def test_bounded_response_and_endpoint(self):
        spec = source_spec("schedules", 2026)
        for body, target in [(b"oversize", spec.metadata_url), (b"ok", spec.download_url)]:
            with (
                self.subTest(target=target),
                patch("scripts.explorer_capture.build_opener") as opener,
            ):
                response = BytesIO(body)
                response.url = target
                response.headers = {}
                opener.return_value.open.return_value = response
                with self.assertRaises(ValueError):
                    source_fetch(spec, "example")(spec.metadata_url, 4)
                self.assertTrue(response.closed)

    def test_bound_capture_preserves_revision_and_restores_original_on_exception(self):
        spec = source_spec("pbp", 2026)

        def build(argv):
            self.assertEqual(argv, ["build", "--workspace", "w", "--output", "out"])
            production_cli.capture("storage", spec, code_revision=REVISION)
            raise RuntimeError("stop")

        with (
            patch.dict(os.environ, {"EXPLORER_METADATA_TOKEN": "example"}),
            patch.object(production_cli, "capture") as original,
            patch.object(production_cli, "main", side_effect=build),
            patch("scripts.explorer_capture.fetch_release") as metadata,
        ):
            with self.assertRaisesRegex(RuntimeError, "stop"):
                main(["--workspace", "w", "--output", "out"])
            self.assertIs(production_cli.capture, original)
            self.assertEqual(original.call_args.args, ("storage", spec))
            self.assertEqual(original.call_args.kwargs["code_revision"], REVISION)
            original.call_args.kwargs["fetch"](spec.metadata_url, 16)
            metadata.assert_called_once_with(spec, 16, "example")
