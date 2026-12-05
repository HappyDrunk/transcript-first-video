#!/usr/bin/env python3
"""Check or render the current draft and report the job's next step."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

if "--structure-only" in sys.argv:
    sys.dont_write_bytecode = True

import stage_timing
import user_prefs
import verify_note


_MISSING = object()


def _command(*args: str) -> str:
    return subprocess.list2cmdline(args) if os.name == "nt" else shlex.join(args)


def _check_error(message: str) -> bool:
    # verify_note also uses its refusal code for errors that prevent checking.
    return message.startswith(("[Errno ", "[WinError ", "'utf-8' codec",
                               "status.json requires a valid reading_level",
                               "only a stopped job can be resumed"))


def _render_result(child: subprocess.CompletedProcess[str], output: Path | None) -> tuple[int, dict]:
    if child.returncode == 0:
        path = str(output.parent.resolve() / output.name) if output is not None else child.stdout.rstrip("\r\n")
        return 0, {"output": path, "warnings": child.stderr.splitlines()}
    notices, marker, error = child.stderr.rpartition("Reading note not written: ")
    if not marker:
        return 1, {"reasons": [child.stderr.strip() or f"renderer exited {child.returncode}"]}
    warnings = []
    reasons = []
    for line in notices.splitlines():
        (reasons if " FAIL:" in line else warnings).append(line)
    return 2, {"reasons": [*reasons, error.rstrip()], "warnings": warnings}


def _verify_result(child: subprocess.CompletedProcess[str]) -> tuple[int, dict]:
    try:
        report = json.loads(child.stdout)
        if not isinstance(report, dict) or type(report.get("allowed")) is not bool:
            raise ValueError("expected a JSON report with an allowed field")
    except ValueError as exc:
        return 1, {"reasons": [f"could not read verify_note.py JSON: {exc}"]}
    reasons = report.get("reasons", [])
    if child.returncode == 0 and report["allowed"]:
        code = 0
    elif child.returncode == 2 and not (len(reasons) == 1 and _check_error(reasons[0])):
        code = 2
    else:
        code = 1
    return code, report


def _next_step(mode: str, code: int, status: dict) -> str:
    if code == 0:
        if mode == "render":
            return "deliver"
        return "review" if status.get("next_step") == "review" else "render"
    if code == 2 and mode != "structure" and status.get("status") == verify_note.NEEDS_USER:
        return "ask-user"
    return "fix-note"


def _emit(result: dict, job: Path, as_json: bool) -> int:
    code, step = result["exit_code"], result["next"]
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return code
    for message in result["reasons"] + result["warnings"]:
        print(message, file=sys.stderr)
    if step == "deliver":
        print(f"成稿：{result['output']}")
        print(stage_timing.markdown([stage_timing.summary_row(job, result["timings"])]))
    elif step == "ask-user":
        print(f"待用户决定。草稿：{job / 'note.md'}，问题：{result['issues']}")
        print("经用户同意后可用 --resume 继续。")
    elif step == "review":
        print("下一步：按 references/review-guide.md 写 review.md，再渲染。")
        print("如用户明确要求快读，可用 --fast 生成带快读标注的成稿。")
    elif code == 2:
        fix = "处理上述问题" if result["mode"] == "render" else "改 note.md"
        print(f"下一步：{fix}后重跑 finish（已用 {result['edit_rounds']}/{result['max_drafts']} 稿）")
    elif code == 0:
        print("结构预检通过。" if result["mode"] == "structure" else "下一步：渲染阅读版。")
    if result["commands"]["next"]:
        print(result["commands"]["next"])
    return code


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("job_dir", type=Path)
    parser.add_argument("--structure-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    destination = parser.add_mutually_exclusive_group()
    destination.add_argument("--output-dir", type=Path, metavar="OUT")
    destination.add_argument("--output", type=Path, metavar="FILE")
    review = parser.add_mutually_exclusive_group()
    review.add_argument("--require-review", action="store_true")
    review.add_argument("--fast", action="store_true")
    parser.add_argument("--keep-frontmatter", action="store_true")
    parser.add_argument("--language", choices=user_prefs.VALID_LANGUAGES)
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(bool(exc.code))

    job = args.job_dir
    rendering = args.output_dir is not None or args.output is not None
    mode = "render" if rendering else "structure" if args.structure_only else "check"
    result = dict(ok=False, exit_code=1, mode=mode, next="fix-note", reasons=[], warnings=[],
                  edit_rounds=0, max_drafts=verify_note.MAX_ORDINARY_DRAFTS, repair_rounds=0,
                  issues=None, output=None, commands={"next": None}, timings=None)
    try:
        if args.resume and (args.structure_only or rendering):
            raise ValueError("--resume requires check mode without --structure-only, --output-dir or --output")
        if args.structure_only and rendering:
            raise ValueError("--structure-only cannot be used with --output-dir or --output")
        if not rendering and (args.require_review or args.fast or args.keep_frontmatter or args.language):
            raise ValueError("--require-review, --fast, --keep-frontmatter and --language require --output-dir or --output")
        if not job.is_dir() or not (job / "status.json").is_file():
            raise ValueError(f"expected a job directory with status.json: {job}")
        previous_status = json.loads((job / "status.json").read_text(encoding="utf-8"))
        if not isinstance(previous_status, dict):
            raise ValueError(f"status.json must contain an object: {job}")
    except (OSError, ValueError) as exc:
        result["reasons"] = [str(exc)]
        return _emit(result, job, args.json)

    scripts = Path(__file__).resolve().parent
    if rendering:
        target = ("--output-dir", str(args.output_dir)) if args.output_dir is not None else ("--output", str(args.output))
        command = [sys.executable, str(scripts / "render_reading_note.py"), "--task-dir", str(job), *target]
        for enabled, flag in ((args.require_review, "--require-review"), (args.fast, "--fast"),
                              (args.keep_frontmatter, "--keep-frontmatter")):
            if enabled:
                command.append(flag)
        if args.language:
            command.extend(("--language", args.language))
    else:
        target = ("--output-dir", "OUT")
        interpreter = [sys.executable, "-B"] if args.structure_only else [sys.executable]
        command = [*interpreter, str(scripts / "verify_note.py"), "--job", str(job), "--json",
                   "--structure-only" if args.structure_only else "--with-coverage"]
        if args.resume:
            command.append("--resume")

    try:
        has_review = mode != "structure" and (job / "review.md").is_file()
        if mode != "structure":
            before_fp = stage_timing.job_fingerprint(job)
            before_timings = previous_status.get("timings", _MISSING)
            before_fetch = stage_timing.fetch_timing(before_timings).get("ended_at")
            started_at, t0 = stage_timing.wall(), stage_timing.mono()
        child = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE if rendering else None,
                               encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8:backslashreplace"))
        if mode != "structure":
            mono_seconds, ended_at = stage_timing.mono() - t0, stage_timing.wall()
        code, report = _render_result(child, args.output) if rendering else _verify_result(child)
        status = verify_note.read_job_status(job)
    except (OSError, ValueError) as exc:
        result["reasons"] = [str(exc)]
        return _emit(result, job, args.json)

    timings = status.get("timings")
    if mode != "structure":
        def guard(current: dict) -> bool:
            if stage_timing.job_fingerprint(job) != before_fp:
                return False
            current_timings = current.get("timings")
            if before_timings is not _MISSING and not isinstance(before_timings, dict):
                return current_timings == before_timings
            return stage_timing.fetch_timing(current_timings).get("ended_at") == before_fetch

        def update(current: dict) -> None:
            stage_timing.close_open_phase(current, "draft", started_at)
            if has_review:
                stage_timing.close_open_phase(current, "review", started_at)
            stage_timing.record_phase_run(current, mode, started_at=started_at, ended_at=ended_at,
                                          mono_seconds=mono_seconds, set_ended=not rendering or code == 0)
            if code != 0:
                stage_timing.open_phase(current, "draft", ended_at)
            elif rendering:
                current["review"]["open_since"] = None
            elif status.get("next_step") == "review" and current["review"]["open_since"] is None:
                stage_timing.open_phase(current, "review", ended_at)

        recorded = stage_timing.update_job_timings(job, update, guard=guard)
        if recorded is not None:
            timings = recorded

    step = _next_step(mode, code, status)
    issues = report.get("issues")
    if issues is None and status.get("issues"):
        issues = str(job / status["issues"])
    base = ("python", "scripts/finish.py", str(job))
    if step == "ask-user":
        next_command = _command(*base, "--resume")
    elif step == "review":
        next_command = _command(*base, *target, "--require-review")
    elif step == "render" and mode != "structure":
        next_command = _command(*base, *target)
    elif step != "deliver":
        next_command = _command(*base, *(("--structure-only",) if mode == "structure" and code == 2 else ()))
    else:
        next_command = None
    result.update(ok=code == 0, exit_code=code, next=step, reasons=report.get("reasons", []),
                  warnings=report.get("warnings", []), edit_rounds=status.get("edit_rounds", 0),
                  repair_rounds=status.get("repair_rounds", 0), issues=issues,
                  output=report.get("output"), commands={"next": next_command}, timings=timings)
    return _emit(result, job, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
