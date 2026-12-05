#!/usr/bin/env python3
"""Resolve delivery preferences and start a transcript-first video job."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import stage_timing
import user_prefs
import verify_note
import youtube_host


def _command(*args: str) -> str:
    return subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)


def _emit(result: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result["ok"]:
        print(f"作业目录: {result['job_dir']}")
        print("下一步：写 selection.md 和 note.md")
        print(f"然后：{result['commands']['finish']}")
    elif result["next"] == "ask-preferences":
        print(result["reason"])
        print(result["commands"]["set_preferences"])
    else:
        print(f"未完成: {result['reason']}")
        if result["next_step"]:
            print(f"建议: {result['next_step']}")
    return result["exit_code"]


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ref", nargs="?", help="YouTube URL or 11-character video ID")
    parser.add_argument("--out", type=Path, default=Path("artifacts"))
    parser.add_argument("--language", choices=user_prefs.VALID_LANGUAGES)
    parser.add_argument("--reading-level", choices=user_prefs.VALID_READING_LEVELS)
    parser.add_argument("--save-pref", action="store_true")
    parser.add_argument("--expected-lang", metavar="LANG")
    parser.add_argument("--asr", choices=("auto", "off", "whisper", "openai"), default="auto")
    parser.add_argument("--settle-transcript", type=Path)
    parser.add_argument("--video-id")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(bool(exc.code))

    result = dict(ok=False, exit_code=1, status=None, next="stop", next_step=None, reason=None,
                  job_dir=None, transcript=None, scaffold=None, language=None, reading_level=None,
                  reading_level_source=None, commands={"finish": None}, timings=None)
    try:
        if args.settle_transcript is not None:
            if not args.video_id or args.ref is not None:
                raise ValueError("use --settle-transcript PATH --video-id ID without a YouTube reference")
            video_id = args.video_id
            source = ["--settle-transcript", str(args.settle_transcript), "--video-id", video_id]
        else:
            if args.ref is None or args.video_id is not None:
                raise ValueError("pass a YouTube URL or ID, or use --settle-transcript PATH --video-id ID")
            video_id, _ = youtube_host.parse_youtube_ref(args.ref)
            source = [video_id]
        job = args.out / youtube_host.job_id_for(video_id)
        job_dir = youtube_host.cite_path(job)
        result["job_dir"] = job_dir
        result["commands"]["finish"] = _command("python", "scripts/finish.py", job_dir)
        previous_status = verify_note.read_job_status(job)
        saved = user_prefs.load_prefs()
        language = args.language or saved.get("language")
        level, level_source = user_prefs.resolve_reading_level(args.reading_level, previous_status)
        result.update(reading_level=level, reading_level_source=level_source)
        if language not in user_prefs.VALID_LANGUAGES:
            result.update(
                exit_code=3, next="ask-preferences",
                reason=("笔记用什么语言写（中文、英文或中英文对照）？要通俗还是精炼？\n"
                        "Which language should the note use (Chinese, English, or both)? Plain or Concise?"),
            )
            example = ["python", "scripts/run.py", *source, "--out", str(args.out),
                       "--language", "中文", "--reading-level", level, "--save-pref"]
            if args.expected_lang is not None:
                example.extend(("--expected-lang", args.expected_lang))
            if args.asr != "auto":
                example.extend(("--asr", args.asr))
            result["commands"]["set_preferences"] = _command(*example)
            return _emit(result, args.json)
        result["language"] = language

        if args.settle_transcript is not None and not args.settle_transcript.is_file():
            raise ValueError(f"settle transcript does not exist: {args.settle_transcript}")
        command = [sys.executable, str(Path(__file__).with_name("youtube_host.py")), *source,
                   "--out", str(args.out), "--language", language, "--asr", args.asr, "--json"]
        if args.reading_level is not None or args.save_pref:
            command.extend(("--reading-level", level))
        if args.save_pref:
            command.append("--save-pref")
        if args.expected_lang is not None:
            command.extend(("--expected-lang", args.expected_lang))

        had_transcript = (job / "transcript.txt").is_file()
        started_at, t0 = stage_timing.wall(), stage_timing.mono()
        child = subprocess.run(command, stdout=subprocess.PIPE, stderr=None, encoding="utf-8",
                               env=dict(os.environ, PYTHONIOENCODING="utf-8:backslashreplace"))
        mono_seconds, ended_at = stage_timing.mono() - t0, stage_timing.wall()
        post_fp = stage_timing.job_fingerprint(job)
        try:
            host = json.loads(child.stdout)
            if not isinstance(host, dict):
                raise ValueError("expected a JSON object")
        except ValueError as exc:
            raise ValueError(f"could not read youtube_host.py JSON: {exc}") from exc
    except (OSError, ValueError, youtube_host.HostError) as exc:
        result["reason"] = str(exc)
        return _emit(result, args.json)

    status, next_step = host.get("status"), host.get("next_step")
    acquired = child.returncode == 0 and status == "transcript_ready"
    result.update(status=status, next_step=next_step, reason=host.get("reason"),
                  transcript=host.get("transcript"), scaffold=host.get("scaffold"),
                  reading_level=host.get("reading_level", level),
                  reading_level_source=host.get("reading_level_source", level_source))
    if (job / "status.json").is_file():
        if acquired or not (had_transcript and (job / "transcript.txt").is_file()):
            def guard(current: dict) -> bool:
                fetch = stage_timing.fetch_timing(current.get("timings"))
                latest_start = stage_timing.parse_iso(fetch.get("started_at"))
                if latest_start is not None and latest_start > started_at:
                    return False
                latest_end = stage_timing.parse_iso(fetch.get("ended_at"))
                if latest_end is not None and latest_end > ended_at:
                    return False
                if not acquired and fetch.get("ok") is True:
                    return False
                return current.get("status") == status and stage_timing.job_fingerprint(job) == post_fp

            result["timings"] = stage_timing.record_fetch(
                job, started_at=started_at, ended_at=ended_at, mono_seconds=mono_seconds,
                ok=acquired, reset=acquired, open_draft=(next_step == "write-note"), guard=guard,
            )
        else:
            result["timings"] = previous_status.get("timings")

    if acquired and next_step == "write-note":
        result.update(ok=True, exit_code=0, next="write-note")
    elif child.returncode == 2 or (child.returncode == 0 and next_step == "retry-timed-transcript"):
        result.update(exit_code=2, next=next_step or "stop")
    elif not result["reason"]:
        result["reason"] = f"unexpected response from youtube_host.py (exit {child.returncode})"
    return _emit(result, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
