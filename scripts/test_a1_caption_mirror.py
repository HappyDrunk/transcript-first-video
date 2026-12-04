#!/usr/bin/env python3
"""Offline contract tests for the A1 caption mirror fallback."""

from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import ssl
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent))

import quality_gate
import youtube_host


VIDEO_ID = "AbCdEf12345"
SOURCE = f"https://www.youtube.com/watch?v={VIDEO_ID}"
MIRROR = "https://mirror.example"
CAPTIONS_PATH = f"/api/v1/captions/{VIDEO_ID}"
TRACK_PATH = f"{CAPTIONS_PATH}?label=English"
TRACK_LIST = json.dumps({"captions": [{
    "label": "English (auto-generated)",
    "languageCode": "en",
    "url": TRACK_PATH,
}]}).encode("utf-8")
VTT = b"""WEBVTT

00:00:00.000 --> 00:00:05.000
We carried the wooden trays outside before sunrise.

00:00:05.000 --> 00:00:10.000
Each tray held paper labels for the herbs growing beside the fence.

00:00:10.000 --> 00:00:15.000
When rain started, a neighbor brought a canvas cover to protect the ink.
"""


class CaptionMirrorTests(unittest.TestCase):
    def setUp(self) -> None:
        tempfile.gettempdir()
        keep = {k: os.environ[k] for k in ("TEMP", "TMP", "TMPDIR", "SYSTEMROOT") if k in os.environ}
        self.enterContext(patch.dict(os.environ, {**keep, "TFV_SCREEN_MODE": "off"}, clear=True))
        self.now = 0.0
        self.enterContext(patch.object(time, "monotonic", side_effect=lambda: self.now))
        self.enterContext(patch.object(youtube_host, "ytdlp_base", return_value=["yt-dlp"]))
        self.enterContext(patch.object(youtube_host, "fetch_ytdlp_captions", return_value={
            "text": None,
            "error": "ERROR: HTTP Error 429: Too Many Requests",
        }))
        self.urlopen = self.enterContext(patch.object(
            urllib.request, "urlopen", side_effect=AssertionError("unexpected urlopen"),
        ))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def run_host(self, asr_choice="auto"):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            result = youtube_host.run_host(
                video_id=VIDEO_ID, source=SOURCE, out_dir=out_dir,
                expected_lang="en", asr_choice=asr_choice, verify=False,
            )
            status_path = out_dir / youtube_host.job_id_for(VIDEO_ID) / "status.json"
            raw_status = status_path.read_text(encoding="utf-8")
        return result, json.loads(raw_status), raw_status

    def mock_http(self, routes):
        def get(url, *, limit, timeout, accept):
            self.assertIn(url, routes, f"unexpected HTTP request to {url}")
            response = routes[url]
            if isinstance(response, Exception):
                raise response
            return response

        return self.enterContext(patch.object(youtube_host, "http_get", side_effect=get))

    def assert_urls(self, http_get, expected):
        self.assertEqual([call.args[0] for call in http_get.call_args_list], expected)

    def attempt(self, attempts, *, layer, ok, source=None):
        matches = [
            entry for entry in attempts
            if entry.get("layer") == layer and entry.get("ok") is ok
            and (source is None or entry.get("source") == source)
        ]
        self.assertTrue(matches, f"missing {source=} {layer=} {ok=} in {attempts!r}")
        return matches[0]

    def assert_ready(self, result, status, *, layer, host):
        self.assertEqual(result.get("exit_code"), 0, status.get("reason"))
        self.assertEqual(result.get("status"), "transcript_ready")
        self.assertEqual(result.get("acquisition"), "caption-mirror")
        for payload in (result, status):
            self.assertEqual(payload.get("mirror_layer"), layer)
            self.assertEqual(payload.get("mirror_host"), host)
        return self.attempt(status["attempts"], layer=layer, ok=True, source="caption-mirror")

    def test_constants_and_scope(self) -> None:
        for removed in ("SEED_INVIDIOUS_INSTANCES", "INSTANCE_LIST"):
            with self.subTest(removed=removed):
                self.assertFalse(hasattr(youtube_host, removed))
        with self.subTest("request timeout"):
            timeout = getattr(youtube_host, "MIRROR_REQUEST_TIMEOUT", 0)
            self.assertGreaterEqual(timeout, 6)
            self.assertLessEqual(timeout, 8)
        with self.subTest("total budget"):
            budget = getattr(youtube_host, "MIRROR_TOTAL_BUDGET", 0)
            self.assertGreater(budget, 0)
            self.assertLessEqual(budget, 30)
        path = Path(youtube_host.__file__)
        source = path.read_text(encoding="utf-8").casefold()
        for banned in ("libredirect", "youtube_transcript_api", "youtube-transcript-api",
                       "chocolatemoo53", "api.invidious.io"):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, source)

    def test_vtt_fixture_passes_quality_gate(self) -> None:
        gate = quality_gate.assess(VTT.decode("utf-8"), expected_lang="en")
        self.assertTrue(gate.passed, gate.reasons)

    def test_explicit_mirror_takes_priority(self) -> None:
        custom = "https://custom.example"
        os.environ["INVIDIOUS_INSTANCE"] = custom
        http = self.mock_http({custom + CAPTIONS_PATH: TRACK_LIST, custom + TRACK_PATH: VTT})
        result, status, _ = self.run_host()
        self.assert_urls(http, [custom + CAPTIONS_PATH, custom + TRACK_PATH])
        self.assert_ready(result, status, layer="env", host="custom.example")

    def test_failed_explicit_mirror_does_not_fall_back(self) -> None:
        custom = "https://bad-custom.example"
        os.environ["INVIDIOUS_INSTANCE"] = custom
        http = self.mock_http({custom + CAPTIONS_PATH: youtube_host.HostError("HTTP 502")})
        result, status, _ = self.run_host()
        self.assert_urls(http, [custom + CAPTIONS_PATH])
        self.assertEqual(result.get("exit_code"), 2)
        self.attempt(status["attempts"], layer="env", ok=False, source="caption-mirror")

    def test_explicit_off_disables_mirror_calls(self) -> None:
        os.environ["INVIDIOUS_INSTANCE"] = "off"
        http = self.mock_http({})
        result = youtube_host.fetch_mirror_captions(VIDEO_ID, "en")
        self.assertFalse(result.get("text"))
        self.assertTrue(result.get("error"))
        with patch.object(youtube_host, "fetch_mirror_captions", wraps=youtube_host.fetch_mirror_captions) as fetch:
            result, _, _ = self.run_host()
        self.assertEqual(result.get("exit_code"), 2)
        fetch.assert_not_called()
        http.assert_not_called()
        self.urlopen.assert_not_called()

    def test_unset_mirror_makes_zero_third_party_requests(self) -> None:
        http = self.mock_http({})
        for instance in (None, "", "  ", "off", "OFF"):
            with self.subTest(instance=instance), patch.dict(os.environ):
                if instance is None:
                    os.environ.pop("INVIDIOUS_INSTANCE", None)
                else:
                    os.environ["INVIDIOUS_INSTANCE"] = instance

                mirrored = youtube_host.fetch_mirror_captions(VIDEO_ID, "en")
                result, status, _ = self.run_host()

                http.assert_not_called()
                self.urlopen.assert_not_called()
                self.assertIsNone(mirrored["text"])
                self.assertEqual(mirrored["mirror_layer"], "env")
                self.assertEqual(mirrored["mirror_attempts"], [])
                self.assertIn("INVIDIOUS_INSTANCE", mirrored["error"])
                if instance in ("off", "OFF"):
                    self.assertIn("disabled", mirrored["error"])
                else:
                    self.assertIn("off by default", mirrored["error"])
                self.assertEqual(result["exit_code"], 2)
                self.assertNotIn("caption-mirror", [attempt["source"] for attempt in status["attempts"]])
                self.assertIn("off by default", status["reason"])
                self.assertIn("INVIDIOUS_INSTANCE", status["reason"])

    def timed_http(self, routes):
        calls = []
        in_flight = 0

        def get(url, *, limit, timeout, accept):
            nonlocal in_flight
            in_flight += 1
            try:
                self.assertEqual(in_flight, 1, "HTTP calls overlapped")
                self.assertIn(url, routes, f"unexpected HTTP request to {url}")
                calls.append((url, timeout, self.now))
                duration, response = routes[url]
                self.now += duration
                if isinstance(response, Exception):
                    raise response
                return response
            finally:
                in_flight -= 1

        self.enterContext(patch.object(youtube_host, "http_get", side_effect=get))
        return calls

    def assert_timeouts(self, calls):
        for url, timeout, started in calls:
            with self.subTest(url=url):
                self.assertGreater(timeout, 0)
                self.assertLessEqual(timeout, 8)
                self.assertLessEqual(timeout, youtube_host.MIRROR_REQUEST_TIMEOUT)
                self.assertLessEqual(timeout, youtube_host.MIRROR_TOTAL_BUDGET - started)

    def assert_budget_exhausted(self, result):
        self.assertFalse(result.get("text"))
        self.assertTrue(any(
            entry.get("ok") is False and "budget" in entry.get("detail", "").casefold()
            for entry in result.get("mirror_attempts", [])
        ), result)

    def test_explicit_mirrors_are_sequential_and_stop_at_budget(self) -> None:
        bases = [f"https://m{index}.example" for index in range(1, 7)]
        os.environ["INVIDIOUS_INSTANCE"] = ",".join(bases)
        urls = [base + CAPTIONS_PATH for base in bases]
        calls = self.timed_http({url: (7.0, youtube_host.HostError("timed out")) for url in urls})
        result = youtube_host.fetch_mirror_captions(VIDEO_ID, "en")
        self.assert_timeouts(calls)
        with self.subTest("call order and budget cutoff"):
            self.assertEqual([url for url, _, _ in calls], urls[:5])
        with self.subTest("fifth request timeout"):
            self.assertGreaterEqual(len(calls), 5)
            self.assertLessEqual(calls[4][1], 2.0)
        self.assert_budget_exhausted(result)

    def test_http_get_wraps_and_redacts_transport_errors(self) -> None:
        for stage, error, detail in (
            ("open", ssl.SSLError("UNEXPECTED_EOF_WHILE_READING token=transportsecret"), "UNEXPECTED_EOF_WHILE_READING"),
            ("read", TimeoutError("timed out token=transportsecret"), "timed out"),
        ):
            with self.subTest(stage=stage):
                self.urlopen.side_effect = error if stage == "open" else None
                response = self.urlopen.return_value.__enter__.return_value
                response.read.side_effect = error if stage == "read" else None
                with self.assertRaises(youtube_host.HostError) as caught:
                    youtube_host.http_get(MIRROR, limit=1024, timeout=7, accept="application/json")
                self.assertIn(detail, str(caught.exception))
                self.assertNotIn("transportsecret", str(caught.exception))

    def test_mirror_error_credentials_are_redacted_in_status(self) -> None:
        custom = "https://alice:supersecretpw@priv.example"
        os.environ["INVIDIOUS_INSTANCE"] = custom
        http = self.mock_http({custom + CAPTIONS_PATH: youtube_host.HostError(
            f"failed {custom}/api?token=toksecret123 Bearer bearersecret456"
        )})
        result, status, raw_status = self.run_host(asr_choice="off")
        self.assert_urls(http, [custom + CAPTIONS_PATH])
        self.assertEqual(result.get("exit_code"), 2)
        for secret in ("supersecretpw", "toksecret123", "bearersecret456"):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, raw_status)
        if status.get("mirror_host"):
            self.assertEqual(status["mirror_host"], "priv.example")

    def test_all_caption_failures_leave_plain_language_hint(self) -> None:
        custom = "https://bad.example"
        os.environ["INVIDIOUS_INSTANCE"] = custom
        http = self.mock_http({custom + CAPTIONS_PATH: youtube_host.HostError("HTTP 502 for caption request")})
        result, status, _ = self.run_host()
        self.assertEqual(result.get("exit_code"), 2)
        self.assertEqual(result.get("status"), "not_finished")
        self.assertIs(result.get("finished"), False)
        self.assertEqual(result.get("next_step"), "configure-asr-or-retry-captions")
        for hint in ("not finished", "off by default", "INVIDIOUS_INSTANCE", "ASR_BACKEND=whisper",
                     "ASR_BACKEND=openai", "No note was written."):
            with self.subTest(hint=hint):
                self.assertIn(hint, status["reason"])
        self.attempt(status["attempts"], layer=None, ok=False, source="yt-dlp")
        self.attempt(status["attempts"], layer="env", ok=False, source="caption-mirror")
        self.assert_urls(http, [custom + CAPTIONS_PATH])

    def test_asr_off_plan_preserves_x_host_compatibility(self) -> None:
        backend, reason = youtube_host.asr_plan("off")
        self.assertEqual(backend, "off")
        self.assertIn("ASR is not configured", reason)


if __name__ == "__main__":
    unittest.main()
