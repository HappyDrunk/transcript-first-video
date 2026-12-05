#!/usr/bin/env python3
"""Record and summarize the five stages of a transcript-first video job."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import verify_note


PHASES = ("fetch", "draft", "check", "review", "render")
_MISSING = object()


def wall() -> datetime:
    return datetime.now(timezone.utc)


def mono() -> float:
    return time.monotonic()


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().removesuffix("+00:00") + "Z"


def parse_iso(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value)
        return dt.astimezone(timezone.utc) if dt.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None


def job_fingerprint(job: Path) -> tuple[str | None, str | None]:
    def digest(name: str) -> str | None:
        try:
            return hashlib.sha256((job / name).read_bytes()).hexdigest()
        except OSError:
            return None

    return digest("transcript.txt"), digest("segments.json")


def fetch_timing(timings: object) -> dict:
    fetch = timings.get("fetch") if isinstance(timings, dict) else None
    return fetch if isinstance(fetch, dict) else {}


def _seconds(value: object) -> float | None:
    if type(value) not in (int, float) or value < 0:
        return None
    try:
        return float(value) if math.isfinite(value) else None
    except OverflowError:
        return None


def normalize_timings(raw: object = _MISSING) -> tuple[dict, bool]:
    """Fill missing fields and report whether stored timing data needed repair."""
    timings = {
        "schema": 1, "clock_issues": 0, "total_seconds": 0.0, "wall_seconds": None,
        **{phase: dict(started_at=None, ended_at=None, seconds=0.0, runs=0, open_since=None)
           for phase in PHASES},
    }
    if raw is _MISSING:
        return timings, False
    if not isinstance(raw, dict) or type(raw.get("schema")) is not int or raw["schema"] != 1:
        timings["clock_issues"] = 1
        return timings, True

    issues = raw.get("clock_issues", 0)
    repaired = type(issues) is not int or issues < 0
    timings["clock_issues"] = 0 if repaired else issues
    for name in PHASES:
        source = raw.get(name, {})
        if not isinstance(source, dict):
            repaired = True
            continue
        phase = timings[name]
        for key in ("started_at", "ended_at", "open_since"):
            value = source.get(key)
            if value is None or isinstance(value, str):
                phase[key] = value
            else:
                repaired = True
        seconds, runs = _seconds(source.get("seconds", 0.0)), source.get("runs", 0)
        if seconds is None or type(runs) is not int or runs < 0:
            repaired = True
        else:
            phase.update(seconds=seconds, runs=runs)
        if name == "fetch" and type(source.get("ok")) is bool:
            phase["ok"] = source["ok"]
    for key in ("total_seconds", "wall_seconds"):
        if key in raw:
            seconds = _seconds(raw[key])
            if seconds is None and (key != "wall_seconds" or raw[key] is not None):
                repaired = True
            else:
                timings[key] = seconds
    timings["clock_issues"] += int(repaired)
    return timings, repaired


def update_job_timings(job: Path, mutator: Callable[[dict], None], *,
                       guard: Callable[[dict], bool] | None = None) -> dict | None:
    try:
        with verify_note.job_lock(job):
            status = verify_note.read_job_status(job)
            if not status and json.loads((job / "status.json").read_text(encoding="utf-8")) != {}:
                raise ValueError("status.json must contain an object")
            if guard is not None and not guard(status):
                print("[WARN] timing not recorded: stale job generation", file=sys.stderr)
                return status.get("timings")
            timings, _ = normalize_timings(status.get("timings", _MISSING))
            mutator(timings)
            timings["total_seconds"] = round(sum(timings[phase]["seconds"] for phase in PHASES), 3)
            fetch_start = parse_iso(timings["fetch"]["started_at"])
            render_end = parse_iso(timings["render"]["ended_at"])
            timings["wall_seconds"] = None
            if fetch_start is not None and render_end is not None:
                elapsed = (render_end - fetch_start).total_seconds()
                if elapsed < 0:
                    timings["clock_issues"] += 1
                else:
                    timings["wall_seconds"] = round(elapsed, 3)
            status["timings"] = timings
            verify_note.write_job_status(job, status)
            return timings
    except (OSError, ValueError, OverflowError) as exc:
        print(f"[WARN] timing not recorded: {exc}", file=sys.stderr)
        return None


def record_fetch(job: Path, *, started_at: datetime, ended_at: datetime,
                 mono_seconds: float, ok: bool, reset: bool = False, open_draft: bool = True,
                 guard: Callable[[dict], bool] | None = None) -> dict | None:
    def update(timings: dict) -> None:
        if reset:
            timings.clear()
            timings.update(normalize_timings()[0])
        record_phase_run(timings, "fetch", started_at=started_at, ended_at=ended_at, mono_seconds=mono_seconds)
        timings["fetch"]["ok"] = ok
        if ok and open_draft:
            open_phase(timings, "draft", ended_at)

    return update_job_timings(job, update, guard=guard)


def close_open_phase(timings: dict, phase: str, now: datetime) -> None:
    entry = timings[phase]
    if entry["open_since"] is None:
        return
    started = parse_iso(entry["open_since"])
    entry["open_since"] = None
    if started is None or now < started:
        timings["clock_issues"] += 1
        return
    record_phase_run(timings, phase, started_at=started, ended_at=now,
                     mono_seconds=(now - started).total_seconds())


def open_phase(timings: dict, phase: str, now: datetime) -> None:
    entry = timings[phase]
    entry["open_since"] = iso(now)
    if entry["started_at"] is None:
        entry["started_at"] = entry["open_since"]


def record_phase_run(timings: dict, phase: str, *, started_at: datetime, ended_at: datetime,
                     mono_seconds: float, set_ended: bool = True) -> None:
    entry = timings[phase]
    entry["seconds"] = round(entry["seconds"] + max(0.0, mono_seconds), 3)
    entry["runs"] += 1
    if entry["started_at"] is None:
        entry["started_at"] = iso(started_at)
    if set_ended:
        entry["ended_at"] = iso(ended_at)


def summary_row(job: Path, raw: object = _MISSING) -> dict:
    timings, _ = normalize_timings(raw)
    has_timings = isinstance(raw, dict) and type(raw.get("schema")) is int and raw["schema"] == 1
    job = job.resolve()
    cwd = Path.cwd().resolve()
    label = job.relative_to(cwd) if job.is_relative_to(cwd) else job
    return {
        "job": label.as_posix(),
        **{name: timings[name]["seconds"] if timings[name]["runs"] else None for name in PHASES},
        "check_runs": timings["check"]["runs"] if timings["check"]["runs"] else None,
        "total_seconds": timings["total_seconds"] if has_timings else None,
        "wall_seconds": timings["wall_seconds"],
    }


def summarize(paths: list[Path]) -> list[dict]:
    status_paths = {
        status.resolve() for path in paths for status in (path / "status.json", *path.glob("*/status.json"))
        if status.is_file()
    }
    rows = []
    for path in sorted(status_paths):
        try:
            status = verify_note.read_job_status(path.parent)
        except (OSError, ValueError):
            status = {}
        rows.append(summary_row(path.parent, status.get("timings", _MISSING)))
    return rows


def markdown(rows: list[dict]) -> str:
    def display(value: float | None) -> str:
        return "—" if value is None else f"{value:.1f}"

    lines = ["| job | fetch | draft | check (runs) | review | render | total | wall |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in rows:
        job = row["job"].replace("|", r"\|").replace("\n", " ")
        check = display(row["check"])
        if row["check_runs"] is not None:
            check += f" ({row['check_runs']})"
        cells = [job, display(row["fetch"]), display(row["draft"]), check,
                 display(row["review"]), display(row["render"]),
                 display(row["total_seconds"]), display(row["wall_seconds"])]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")

    parser = argparse.ArgumentParser(description=__doc__)
    summary = parser.add_subparsers(dest="command", required=True).add_parser("summary")
    summary.add_argument("paths", nargs="+", type=Path)
    summary.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    rows = summarize(args.paths)
    print(json.dumps(rows, ensure_ascii=False, indent=2) if args.json else markdown(rows))
    return 0 if rows else 1


if __name__ == "__main__":
    raise SystemExit(main())
