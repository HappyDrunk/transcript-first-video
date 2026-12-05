#!/usr/bin/env python3
"""Offline integration tests for run, finish, and their timing records."""

from __future__ import annotations

import ast
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

import finish  # noqa: E402
import run  # noqa: E402
import stage_timing  # noqa: E402
import verify_note  # noqa: E402
from test_helpers import EN_NOTE, EN_TRANSCRIPT, FIXTURES, ROOT, write_coverage_job, write_job  # noqa: E402
from verify_rules import MISSING_TIMESTAMPS  # noqa: E402


VIDEO_ID = "KwhgfwOSToQ"
EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)


def instant(seconds: float) -> datetime:
    return EPOCH + timedelta(seconds=seconds)


def stamp(seconds: float) -> str:
    return stage_timing.iso(instant(seconds))


class RunFinishTimingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.out = self.root / "jobs"
        self.fetched = self.out / f"youtube_{VIDEO_ID}"
        env = patch.dict(os.environ, APPDATA=str(self.root / "appdata"),
                         XDG_CONFIG_HOME=str(self.root / "config"), TFV_SCREEN_MODE="off",
                         PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        env.start()
        self.addCleanup(env.stop)

    def cli(self, script: str, *args: str | Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script), *(str(arg) for arg in args)],
            cwd=self.root, capture_output=True, encoding="utf-8", timeout=20,
        )

    def report(self, result: subprocess.CompletedProcess[str], code: int) -> dict:
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        if "exit_code" in payload:
            self.assertEqual(payload["exit_code"], code)
            self.assertIs(payload["ok"], code == 0)
        return payload

    def settle(self, filename: str, *args: str) -> subprocess.CompletedProcess[str]:
        transcript = self.root / filename
        transcript.write_bytes((FIXTURES / filename).read_bytes())
        return self.cli("run.py", "--settle-transcript", transcript, "--video-id", VIDEO_ID,
                        "--out", self.out, "--expected-lang", "en", "--asr", "off", *args)

    def short_job(self) -> Path:
        selection = (FIXTURES / "usable_selection.md").read_text(encoding="utf-8")
        return write_coverage_job(self.root / "job", EN_NOTE, EN_TRANSCRIPT, selection, 120)

    def note(self, job: Path, text: str) -> None:
        (job / "note.md").write_text(text, encoding="utf-8", newline="\n")

    def break_quote(self, job: Path, replacement: str) -> None:
        self.note(job, EN_NOTE.replace("> [00:30] Snip the black", f"> [00:30] {replacement} the black", 1))

    def status(self, job: Path) -> dict:
        return json.loads((job / "status.json").read_bytes())

    def seed_fetch(self, job: Path) -> dict:
        return stage_timing.record_fetch(job, started_at=instant(0), ended_at=instant(5),
                                         mono_seconds=5.0, ok=True)

    def finish_at(self, job: Path, code: int, *args: str | Path,
                  start: float, end: float, seconds: float) -> dict:
        stdout, stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(stage_timing, "wall", side_effect=[instant(start), instant(end)]),
            patch.object(stage_timing, "mono", side_effect=[100.0, 100.0 + seconds]),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            actual = finish.main([str(job), *(str(arg) for arg in args), "--json"])
        return self.report(subprocess.CompletedProcess([], actual, stdout.getvalue(), stderr.getvalue()), code)

    def test_run_without_prefs_exits_3_and_fetches_nothing(self):
        result = self.settle("usable_en_timed_transcript.txt", "--json")
        report = self.report(result, 3)
        self.assertEqual(report["next"], "ask-preferences")
        self.assertIn("Which language", report["reason"])
        self.assertIn("--save-pref", report["commands"]["set_preferences"])
        self.assertFalse(self.out.exists())

    def test_run_settle_success_prints_job_dir_and_next_step(self):
        result = self.settle("usable_en_timed_transcript.txt", "--language", "英文", "--reading-level", "plain")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("作业目录: ", result.stdout)
        self.assertIn(self.fetched.name, result.stdout)
        self.assertIn("写 selection.md 和 note.md", result.stdout)
        self.assertTrue((self.fetched / "transcript.txt").is_file())
        timings = self.status(self.fetched)["timings"]
        self.assertEqual(timings["fetch"]["runs"], 1)
        self.assertTrue(timings["fetch"]["ok"])
        self.assertEqual(timings["draft"]["open_since"], timings["fetch"]["ended_at"])
        self.assertIsNotNone(timings["draft"]["open_since"])

    def test_run_untimed_transcript_exits_2_with_missing_timestamps(self):
        result = self.settle("usable_en_transcript.txt", "--language", "英文", "--json")
        report = self.report(result, 2)
        self.assertEqual(report["status"], "transcript_ready")
        self.assertEqual(report["next"], "retry-timed-transcript")
        self.assertEqual(report["reason"], MISSING_TIMESTAMPS)
        self.assertIsNone(report["timings"]["draft"]["open_since"])

    def test_run_empty_transcript_exits_2_reason_passthrough(self):
        result = self.settle("empty_transcript.txt", "--language", "英文", "--json")
        report = self.report(result, 2)
        host = self.cli("youtube_host.py", "--settle-transcript", self.root / "empty_transcript.txt",
                        "--video-id", VIDEO_ID, "--out", self.root / "host-only",
                        "--language", "英文", "--expected-lang", "en", "--asr", "off", "--json")
        self.assertEqual(report["reason"], self.report(host, 2)["reason"])
        self.assertFalse(report["timings"]["fetch"]["ok"])
        self.assertIsNone(report["timings"]["draft"]["open_since"])

    def test_refetch_success_resets_timings_failed_refetch_keeps_them(self):
        opts = ("--language", "英文", "--json")
        self.report(self.settle("usable_en_timed_transcript.txt", *opts), 0)
        job = self.fetched

        def add_check(timings: dict) -> None:
            stage_timing.record_phase_run(timings, "check", started_at=instant(5),
                                          ended_at=instant(12), mono_seconds=7)

        previous = stage_timing.update_job_timings(job, add_check)
        old_transcript = (job / "transcript.txt").read_bytes()
        failed = self.report(self.settle("empty_transcript.txt", *opts), 2)
        self.assertEqual(failed["timings"], previous)
        self.assertEqual(self.status(job)["timings"], previous)
        self.assertEqual(self.status(job)["last_attempt"]["reason"], failed["reason"])
        self.assertEqual((job / "transcript.txt").read_bytes(), old_transcript)

        fresh = self.report(self.settle("usable_en_timed_transcript.txt", *opts), 0)["timings"]
        self.assertEqual(self.status(job)["timings"], fresh)
        self.assertEqual(fresh["fetch"]["runs"], 1)
        self.assertEqual((fresh["check"]["runs"], fresh["check"]["seconds"]), (0, 0))
        self.assertEqual(fresh["draft"]["open_since"], fresh["fetch"]["ended_at"])

    def test_stale_wrapper_does_not_overwrite_newer_job_timings(self):
        record_fetch = stage_timing.record_fetch
        installed = None

        def record_after_newer_fetch(job, **kwargs):
            nonlocal installed
            record_fetch(job, started_at=instant(10), ended_at=instant(15), mono_seconds=5,
                         ok=True, reset=True)
            installed = (job / "status.json").read_bytes()
            return record_fetch(job, **kwargs)

        with self.subTest(wrapper="run"):
            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                patch.object(stage_timing, "wall", side_effect=[instant(0), instant(20)]),
                patch.object(stage_timing, "record_fetch", side_effect=record_after_newer_fetch),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                code = run.main([
                    "--settle-transcript", str(FIXTURES / "usable_en_timed_transcript.txt"),
                    "--video-id", VIDEO_ID, "--out", str(self.out), "--language", "英文", "--asr", "off", "--json",
                ])
            report = self.report(subprocess.CompletedProcess([], code, stdout.getvalue(), stderr.getvalue()), 0)
            self.assertEqual(report["timings"], json.loads(installed)["timings"])
            self.assertEqual((self.fetched / "status.json").read_bytes(), installed)
            self.assertIn("[WARN] timing not recorded: stale job generation", stderr.getvalue())

        with self.subTest(wrapper="run", acquired=False):
            out = self.root / "concurrent jobs"
            job = out / self.fetched.name
            status_path = job / "status.json"

            def fail_after_success(command, **kwargs):
                nonlocal installed
                out.mkdir()
                write_job(job)
                self.seed_fetch(job)
                installed = status_path.read_bytes()
                return subprocess.CompletedProcess(
                    command, 2, json.dumps({"status": "transcript_ready", "next_step": "retry-timed-transcript"}),
                )

            stdout, stderr = io.StringIO(), io.StringIO()
            with (
                patch.object(run.subprocess, "run", side_effect=fail_after_success),
                patch.object(stage_timing, "wall", side_effect=[instant(10), instant(15)]),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                code = run.main([VIDEO_ID, "--out", str(out), "--language", "英文", "--asr", "off", "--json"])
            report = self.report(subprocess.CompletedProcess([], code, stdout.getvalue(), stderr.getvalue()), 2)
            self.assertIs(report["timings"]["fetch"]["ok"], True)
            self.assertEqual(status_path.read_bytes(), installed)

        with self.subTest(wrapper="finish"):
            job = self.short_job()
            self.seed_fetch(job)
            status_path = job / "status.json"
            invoke = subprocess.run

            def refetch_after_check(*args, **kwargs):
                nonlocal installed
                child = invoke(*args, **kwargs)
                (job / "transcript.txt").write_text("Replacement transcript\n", encoding="utf-8")
                record_fetch(job, started_at=instant(1), ended_at=instant(5), mono_seconds=4,
                             ok=True, reset=True)
                installed = status_path.read_bytes()
                return child

            with patch.object(finish.subprocess, "run", side_effect=refetch_after_check):
                report = self.finish_at(job, 0, start=12, end=13, seconds=1)
            self.assertEqual(report["timings"], json.loads(installed)["timings"])
            self.assertEqual(status_path.read_bytes(), installed)

        with self.subTest(wrapper="finish", before_timings=[]):
            job = self.root / "job with corrupt timings"
            write_job(job)
            verify_note.write_job_status(job, dict(self.status(job), timings=[]))
            status_path = job / "status.json"
            transcript = (job / "transcript.txt").read_bytes()

            def refetch_same_transcript_after_check(*args, **kwargs):
                nonlocal installed
                child = invoke(*args, **kwargs)
                record_fetch(job, started_at=instant(13), ended_at=instant(14), mono_seconds=1,
                             ok=True, reset=True)
                installed = status_path.read_bytes()
                return child

            with patch.object(finish.subprocess, "run", side_effect=refetch_same_transcript_after_check):
                report = self.finish_at(job, 0, start=12, end=15, seconds=1)
            self.assertEqual(report["timings"], json.loads(installed)["timings"])
            self.assertEqual(status_path.read_bytes(), installed)
            self.assertEqual((job / "transcript.txt").read_bytes(), transcript)

    def test_finish_structure_only_leaves_status_bytes_identical(self):
        job = self.short_job()
        self.seed_fetch(job)
        before = {path.name: path.read_bytes() for path in job.iterdir()}
        result = self.cli("finish.py", job, "--structure-only", "--json")
        report = self.report(result, 0)
        self.assertEqual(report["mode"], "structure")
        self.assertEqual(report["timings"], json.loads(before["status.json"])["timings"])
        self.assertEqual({path.name: path.read_bytes() for path in job.iterdir()}, before)

    def test_structure_only_does_not_write_pycache(self):
        job = self.short_job()
        status_path = job / "status.json"
        before = status_path.read_bytes()
        scripts = self.root / "scripts"
        scripts.mkdir()
        source = ROOT / "scripts"
        for name in ("finish.py", "stage_timing.py", "user_prefs.py", "verify_note.py", "coverage_check.py",
                     "knowledge_note.py", "verify_rules.py", "quality_gate.py", "c04c_review.py"):
            shutil.copyfile(source / name, scripts / name)
        shutil.copytree(source / "verify_rules_pkg", scripts / "verify_rules_pkg",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        env = os.environ.copy()
        env.pop("PYTHONDONTWRITEBYTECODE", None)
        env.pop("PYTHONPYCACHEPREFIX", None)
        self.assertEqual(list(self.root.rglob("__pycache__")), [])

        result = subprocess.run([sys.executable, str(scripts / "finish.py"), str(job), "--structure-only"],
                                cwd=self.root, env=env, capture_output=True, encoding="utf-8", timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(status_path.read_bytes(), before)
        self.assertEqual(list(self.root.rglob("__pycache__")), [])

    def test_finish_draft_accumulates_across_failed_checks_with_fake_clock(self):
        job = self.short_job()
        self.seed_fetch(job)
        self.break_quote(job, "Preserve")
        first = self.finish_at(job, 2, start=15, end=18, seconds=2.5)
        self.assertEqual(first["next"], "fix-note")
        self.assertEqual(first["timings"]["draft"]["seconds"], 10)
        self.assertEqual(first["timings"]["draft"]["open_since"], stamp(18))
        self.assertEqual((first["edit_rounds"], first["repair_rounds"]), (1, 1))

        self.break_quote(job, "Inspect")
        second = self.finish_at(job, 2, start=28, end=30, seconds=1.5)
        timings = second["timings"]
        self.assertEqual(self.status(job)["timings"], timings)
        self.assertEqual((second["edit_rounds"], second["repair_rounds"]), (2, 2))
        self.assertEqual((timings["draft"]["seconds"], timings["draft"]["runs"]), (20, 2))
        self.assertEqual(timings["draft"]["open_since"], stamp(30))
        self.assertEqual(timings["draft"]["ended_at"], stamp(28))
        self.assertEqual((timings["check"]["seconds"], timings["check"]["runs"]), (4, 2))
        self.assertEqual(timings["total_seconds"], 29)

    def test_finish_fourth_draft_stops_and_reports_ask_user(self):
        job = self.short_job()
        for draft in range(1, verify_note.MAX_ORDINARY_DRAFTS + 1):
            self.note(job, EN_NOTE.replace("title: ", f"title: Draft {draft} ", 1))
            checked = self.report(self.cli("finish.py", job, "--json"), 0)
            self.assertEqual(checked["next"], "render")
            self.assertEqual(checked["edit_rounds"], draft)
            self.assertEqual(checked["repair_rounds"], 0)

        self.note(job, EN_NOTE)
        stopped = self.report(self.cli("finish.py", job, "--json"), 2)
        self.assertEqual(stopped["next"], "ask-user")
        self.assertEqual((stopped["edit_rounds"], stopped["max_drafts"], stopped["repair_rounds"]), (4, 3, 0))
        self.assertIn(verify_note.DRAFT_LIMIT_MESSAGE, stopped["reasons"])
        self.assertEqual(self.status(job)["status"], verify_note.NEEDS_USER)
        self.assertEqual(Path(stopped["issues"]), job / "issues.md")
        self.assertIn(verify_note.DRAFT_LIMIT_MESSAGE, (job / "issues.md").read_text(encoding="utf-8"))
        self.assertIn("--resume", stopped["commands"]["next"])
        human = self.cli("finish.py", job)
        self.assertEqual(human.returncode, 2, human.stdout + human.stderr)
        self.assertIn("issues.md", human.stdout)
        self.assertIn("--resume", human.stdout)

    def test_finish_resume_keeps_timings_and_starts_new_batch(self):
        job = self.short_job()
        seed = self.seed_fetch(job)
        for index, replacement in enumerate(("Preserve", "Replace", "Inspect"), start=1):
            self.break_quote(job, replacement)
            previous = self.finish_at(job, 2, start=10 * index, end=10 * index + 2, seconds=1)
        self.assertEqual(previous["next"], "ask-user")
        self.assertEqual((previous["edit_rounds"], previous["repair_rounds"]), (3, 3))
        self.note(job, EN_NOTE)
        resumed = self.finish_at(job, 0, "--resume", start=40, end=43, seconds=2)
        timings = resumed["timings"]
        self.assertEqual(resumed["next"], "render")
        self.assertEqual((resumed["edit_rounds"], resumed["repair_rounds"]), (1, 0))
        self.assertEqual(timings["fetch"], seed["fetch"])
        self.assertEqual((timings["draft"]["seconds"], timings["draft"]["runs"]), (29, 4))
        self.assertEqual((timings["check"]["seconds"], timings["check"]["runs"]), (5, 4))
        self.assertIsNone(timings["draft"]["open_since"])
        saved = self.status(job)
        self.assertEqual(saved["timings"], timings)
        self.assertEqual(saved["previous_attempts"][-1]["timings"], previous["timings"])
        self.assertTrue((job / "issues.prev.md").is_file())

    def test_finish_c04c_pending_guides_review_and_render_without_review_still_refused(self):
        job = self.short_job()
        self.seed_fetch(job)
        self.note(job, EN_NOTE.replace("stopping two centimeters below the rim",
                                       "stopping 21.1 centimeters below the rim", 1))
        human = self.cli("finish.py", job)
        self.assertEqual(human.returncode, 0, human.stdout + human.stderr)
        self.assertIn("references/review-guide.md", human.stdout)
        self.assertIn("--fast", human.stdout)
        start = self.status(job)["timings"]["review"]["open_since"]
        self.assertIsNotNone(start)
        checked = self.report(self.cli("finish.py", job, "--json"), 0)
        self.assertEqual(checked["next"], "review")
        self.assertEqual(checked["timings"]["review"]["open_since"], start)
        self.assertTrue(any("C04c-001" in warning for warning in checked["warnings"]))
        self.assertEqual((checked["edit_rounds"], checked["repair_rounds"]), (1, 0))
        self.assertFalse(self.status(job)["finished"])
        self.assertIn("--require-review", checked["commands"]["next"])

        target = self.root / "reading"
        refused = self.report(self.cli("finish.py", job, "--output-dir", target, "--json"), 2)
        self.assertEqual(refused["next"], "fix-note")
        self.assertIn("C04c warnings require a bound review", "\n".join(refused["reasons"]))
        self.assertFalse(target.exists())
        self.assertIsNone(refused["output"])
        self.assertEqual((refused["edit_rounds"], refused["repair_rounds"]), (1, 0))
        timings = refused["timings"]
        self.assertEqual(timings["render"]["runs"], 1)
        self.assertIsNone(timings["render"]["ended_at"])
        self.assertEqual(timings["review"]["open_since"], start)
        self.assertIsNotNone(timings["draft"]["open_since"])

        fast = self.report(self.cli("finish.py", job, "--output-dir", target, "--fast", "--json"), 0)
        self.assertEqual(fast["next"], "deliver")
        self.assertIsNone(fast["timings"]["review"]["open_since"])
        self.assertEqual(fast["timings"]["review"]["runs"], 0)

    def test_finish_render_records_render_phase_and_deliver(self):
        job = self.root / "job"
        write_job(job)
        self.seed_fetch(job)
        checked = self.finish_at(job, 0, start=15, end=18, seconds=2)
        self.assertEqual(checked["next"], "render")
        verifier = self.status(job)["verifier"]
        header = {"inputs": verifier["inputs"], "result": "clear", "reviewer": "self",
                  "c04c_sha256": verifier["c04c_sha256"]}
        (job / "review.md").write_text(f"<!-- tfv-review: {json.dumps(header)} -->\n\n## C04c 告警裁定\n无\n",
                                       encoding="utf-8")
        stage_timing.update_job_timings(job, lambda timings: stage_timing.open_phase(timings, "review", instant(18)))
        target = self.root / "reading copies"
        rendered = self.finish_at(job, 0, "--output-dir", target, "--require-review",
                                  start=28, end=32, seconds=3)
        self.assertEqual(rendered["mode"], "render")
        self.assertEqual(rendered["next"], "deliver")
        self.assertIsNone(rendered["commands"]["next"])
        output = Path(rendered["output"])
        self.assertEqual(output.parent, target.resolve())
        self.assertTrue(output.is_file())
        timings = rendered["timings"]
        self.assertEqual(timings["render"]["seconds"], 3)
        self.assertEqual(timings["render"]["runs"], 1)
        self.assertEqual(timings["render"]["ended_at"], stamp(32))
        self.assertEqual(timings["review"]["seconds"], 10)
        self.assertIsNone(timings["review"]["open_since"])
        self.assertEqual(timings["total_seconds"], 30)
        self.assertEqual(timings["wall_seconds"], 32)
        saved = self.status(job)
        self.assertEqual(saved["next_step"], "deliver")
        self.assertEqual(saved["timings"], timings)

        explicit = self.root / "explicit reading.md"
        human = self.cli("finish.py", job, "--output", explicit, "--require-review",
                         "--keep-frontmatter", "--language", "英文")
        self.assertEqual(human.returncode, 0, human.stdout + human.stderr)
        self.assertIn(str(explicit), human.stdout)
        self.assertIn("| job | fetch | draft | check (runs) | review | render | total | wall |", human.stdout)
        self.assertTrue(explicit.read_text(encoding="utf-8").startswith("---\n"))

    def test_require_review_and_fast_are_mutually_exclusive(self):
        job = self.short_job()
        path = job / "status.json"
        before = path.read_bytes()
        for args in (
            ("--output-dir", self.root / "out", "--require-review", "--fast"),
            ("--output-dir", self.root / "out", "--output", self.root / "reading.md"),
            ("--resume", "--structure-only"),
            ("--resume", "--output", self.root / "reading.md"),
            ("--structure-only", "--output-dir", self.root / "out"),
            ("--require-review",), ("--fast",), ("--keep-frontmatter",), ("--language", "英文"),
        ):
            with self.subTest(args=args):
                rejected = self.cli("finish.py", job, *args)
                self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
                self.assertEqual(path.read_bytes(), before)
        no_status = self.root / "no status"
        no_status.mkdir()
        for missing in (no_status, self.root / "no job"):
            with self.subTest(missing=missing):
                self.report(self.cli("finish.py", missing, "--json"), 1)

    def test_backward_clock_does_not_go_negative_and_counts_issue(self):
        job = self.short_job()
        self.seed_fetch(job)
        self.break_quote(job, "Preserve")
        report = self.finish_at(job, 2, start=2, end=1, seconds=1.25)
        timings = report["timings"]
        self.assertEqual(timings["clock_issues"], 1)
        self.assertEqual(timings["draft"]["seconds"], 0)
        self.assertEqual(timings["draft"]["open_since"], stamp(1))
        self.assertEqual(timings["check"]["seconds"], 1.25)
        self.assertEqual(timings["total_seconds"], 6.25)
        self.assertIsNone(timings["wall_seconds"])

    def test_extreme_offset_iso_does_not_crash_finish(self):
        job = self.short_job()
        self.seed_fetch(job)
        for value in ("0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"):
            with self.subTest(value=value):
                status = self.status(job)
                status["timings"]["draft"].update(started_at=None, open_since=value)
                verify_note.write_job_status(job, status)
                report = self.report(self.cli("finish.py", job, "--json"), 0)
                self.assertGreaterEqual(report["timings"]["clock_issues"], 1)
                self.assertIsNone(stage_timing.parse_iso(value))

    def test_corrupt_timings_is_rebuilt_not_fatal(self):
        job = self.short_job()
        for broken in ("old data", {"schema": 2}, {"schema": 1, "check": [-10]}):
            with self.subTest(timings=broken):
                verify_note.write_job_status(job, dict(self.status(job), timings=broken))
                report = self.finish_at(job, 0, start=10, end=11, seconds=0.75)
                timings = report["timings"]
                self.assertEqual(self.status(job)["timings"], timings)
                self.assertEqual(timings["schema"], 1)
                self.assertEqual(timings["clock_issues"], 1)
                self.assertEqual(timings["check"]["runs"], 1)
                self.assertEqual(timings["check"]["seconds"], 0.75)
                self.assertEqual(timings["total_seconds"], 0.75)

    def test_summary_markdown_from_real_and_legacy_status(self):
        job = self.short_job()
        self.seed_fetch(job)
        self.finish_at(job, 0, start=12, end=13, seconds=1)
        legacy = ROOT / "evals" / "results" / "live"
        paths = [job / "status.json", *legacy.glob("*/status.json")]
        self.assertGreater(len(paths), 1)
        before = {path: path.read_bytes() for path in paths}

        result = self.cli("stage_timing.py", "summary", job, legacy)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("| job | 5.0 | 7.0 | 1.0 (1) | — | — | 13.0 | — |", result.stdout)
        for path in paths[1:]:
            self.assertIn(f"/{path.parent.name} | — | — | — | — | — | — | — |", result.stdout)
        self.assertEqual({path: path.read_bytes() for path in paths}, before)

    def test_new_scripts_lf_only_stdlib_only_and_under_400_lines(self):
        scripts = ROOT / "scripts"
        local = {path.stem for path in scripts.glob("*.py")}
        local.update(path.parent.name for path in scripts.glob("*/__init__.py"))
        allowed = sys.stdlib_module_names | local
        limits = {"finish.py": 240, "run.py": 180, "stage_timing.py": 270, "install_check.py": 400}
        files = (*limits, Path(__file__).name, "README.md")
        for filename in files:
            with self.subTest(filename=filename):
                data = (scripts / filename).read_bytes()
                self.assertNotIn(b"\r", data)
                self.assertTrue(data.endswith(b"\n"))
                if filename == "README.md":
                    continue
                if filename in limits:
                    self.assertLessEqual(len(data.splitlines()), limits[filename])
                for node in ast.walk(ast.parse(data, filename=filename)):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            self.assertIn(alias.name.split(".")[0], allowed)
                    elif isinstance(node, ast.ImportFrom):
                        self.assertIn((node.module or "").split(".")[0], allowed)


if __name__ == "__main__":
    unittest.main()
