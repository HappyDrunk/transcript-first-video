"""Transcript and screen evidence used to build verification context."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from bisect import bisect_left, bisect_right
from pathlib import Path

import knowledge_note
import quality_gate

from .patterns import (
    QUOTE_WINDOW, _STAMP, _FRONTMATTER, SCREEN_TAG, UNCERTAIN_SCREEN_TAG, SCREEN_FILE,
    SLIDE_MARKER,
)
from .text import (
    _fold, clock_seconds,
)
from .models import (
    QuoteMatch, Quote, RuleContext,
)
from .structure import (
    delivery_sections, delivery_evidence,
)


def parse_stamp(text: str) -> tuple[int | None, str]:
    match = _STAMP.match(text.strip())
    stamp = clock_seconds(match[1]) if match else None
    return (stamp, text.strip()[match.end():].strip()) if stamp is not None else (None, text.strip())


def screen_mode(job: Path | None = None) -> str:
    screen = _screen_status(job) if job is not None else None
    if screen is not None and "requested_mode" in screen:
        mode = screen.get("mode")
        if mode in ("slides", "nameplate") and _screen_source(job / SCREEN_FILE, screen) is not None:
            return mode
        return "off"
    # Archives before the host recorded its choice retain the older override.
    if "TFV_SCREEN_MODE" in os.environ or job is None:
        value = os.environ.get("TFV_SCREEN_MODE", "").strip().casefold()
        return value if value in {"slides", "nameplate"} else "off"
    source = _screen_source(job / SCREEN_FILE)
    screen = source[1] if source is not None else None
    mode = screen.get("mode") if screen is not None else None
    return mode if isinstance(mode, str) and mode in {"slides", "nameplate"} else "off"


def screen_tag(text: str) -> str:
    return next((tag for tag in (SCREEN_TAG, UNCERTAIN_SCREEN_TAG) if text.startswith(tag)), "")


def _screen_status(job: Path) -> dict | None:
    try:
        status = json.loads((job / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    screen = status.get("screen_ocr") if isinstance(status, dict) else None
    return screen if isinstance(screen, dict) else None


def screen_unread(screen: object) -> bool:
    """Shared by the reading notice and the fallback absence guard."""
    return isinstance(screen, dict) and screen.get("state") == "fallback" and screen.get("result") != "not_found"


def _screen_source(path: Path, screen: dict | None = None) -> tuple[list[str], dict | None] | None:
    try:
        content = path.read_bytes()
        lines = content.decode("utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return None
    if screen is None:
        screen = _screen_status(path.parent)
    if screen is not None and (
        screen.get("state") != "ready" or screen.get("sha256") != hashlib.sha256(content).hexdigest()
    ):
        return None
    return lines, screen


def _screen_lines(path: Path, *, require_slides: bool = False) -> list[str] | None:
    source = _screen_source(path)
    if source is None:
        return None
    lines, screen = source
    if require_slides and (screen is None or screen.get("mode") != "slides"):
        return None
    return lines


def screen_slide_groups(path: Path) -> list[tuple[int, int]]:
    if screen_mode(path.parent) != "slides":
        return []
    lines = _screen_lines(path, require_slides=True)
    if lines is None:
        return []
    groups = []
    for line in lines:
        stamp, tagged = parse_stamp(line)
        marker = SLIDE_MARKER.fullmatch(tagged)
        if stamp is not None and marker:
            groups.append((int(marker[1]), stamp))
    if not groups:
        try:
            screen = json.loads(path.with_name("status.json").read_text(encoding="utf-8"))["screen_ocr"]
        except (OSError, ValueError, KeyError, TypeError):
            return []
        if type(screen.get("slide_count")) is int and screen["slide_count"] == 1:
            for line in lines:
                stamp, tagged = parse_stamp(line)
                tag = screen_tag(tagged)
                if stamp is not None and tag and tagged[len(tag):].strip():
                    return [(1, stamp)]
    return groups


def _screen_index(path: Path) -> dict[str, tuple[QuoteMatch, ...]]:
    matches: dict[str, list[QuoteMatch]] = {}
    for line_index, line in enumerate(_screen_lines(path) or []):
        stamp, tagged = parse_stamp(line)
        if stamp is None or not tagged.startswith(SCREEN_TAG):
            continue
        text = tagged[len(SCREEN_TAG):].strip()
        if text:
            cue = quality_gate.Segment(stamp, stamp, text)
            matches.setdefault(text, []).append(QuoteMatch(line_index, (cue,)))
    return {text: tuple(locations) for text, locations in matches.items()}


def _fmt(seconds: int) -> str:
    return quality_gate.format_stamp(seconds)[1:-1]


def _speech(ctx: RuleContext) -> str:
    return ctx.speech


def _checked_clock(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) and number >= 0 else None


def selection_endpoint(segments: list[quality_gate.Segment], duration: object) -> int | None:
    """Return the exclusive end of the last selection unit."""
    latest = max((cue.start for cue in segments if cue.start is not None), default=None)
    if latest is None:
        return None
    clock_end = max((cue.end for cue in segments if cue.end is not None
                     and cue.start is not None and cue.end > cue.start), default=0)
    return max(math.ceil(max(_checked_clock(duration) or 0, clock_end)), math.floor(latest) + 1)


def transcript_segments(raw: str, sidecar: Path) -> list[quality_gate.Segment]:
    """Use real cue clocks. A sidecar must describe the same current transcript."""
    lines = []
    for line in raw.lstrip("\ufeff").splitlines():
        stamp, text = parse_stamp(line)
        if text:
            lines.append(quality_gate.Segment(stamp, stamp, text))
    if not any(cue.start is not None for cue in lines):
        parsed = quality_gate.prepare_segments(raw)
        if any(cue.start is not None for cue in parsed):
            return parsed
    try:
        data = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return lines
    if not isinstance(data, list) or len(data) != len(lines):
        return lines
    cues = []
    for row, line in zip(data, lines):
        if not isinstance(row, dict) or not isinstance(row.get("text"), str):
            return lines
        start, end = _checked_clock(row.get("start")), _checked_clock(row.get("end"))
        if (
            _fold(row["text"]) != _fold(line.text)
            or (line.start is not None and (start is None or int(start) != line.start))
            or (end is not None and (start is None or end < start))
        ):
            return lines
        cues.append(quality_gate.Segment(start, end, line.text))
    return cues


class TranscriptIndex:
    """Fold whitespace and case once. Keep cue spans for each exact occurrence."""

    def __init__(self, segments: list[quality_gate.Segment]):
        self.cues = [segment for segment in segments if segment.text.strip()]
        parts = [_fold(cue.text) for cue in self.cues]
        self.text = " ".join(parts)
        self.starts, self.ends = [], []
        cursor = 0
        for part in parts:
            self.starts.append(cursor)
            cursor += len(part)
            self.ends.append(cursor)
            cursor += 1

    def matches(self, text: str) -> tuple[QuoteMatch, ...]:
        needle = _fold(text)
        if len(needle) < QUOTE_WINDOW:
            return ()
        found = []
        offset = self.text.find(needle)
        while offset >= 0:
            first = bisect_right(self.ends, offset)
            last = bisect_left(self.starts, offset + len(needle))
            found.append(QuoteMatch(offset, tuple(self.cues[first:last])))
            offset = self.text.find(needle, offset + 1)
        return tuple(found)


def _verbatim_haystack(segments: list[quality_gate.Segment], speech: str) -> str:
    return TranscriptIndex(segments).text if segments else _fold(speech)


def _end_quotes(
    body: str, index: TranscriptIndex, screen: dict[str, tuple[QuoteMatch, ...]] | None,
) -> tuple[list[Quote], list[str]]:
    quotes, errors = [], []
    for line in body.splitlines():
        if not line.strip():
            continue
        raw = re.fullmatch(r">[ \t]+([^\n]+)", line.strip())
        if raw is None:
            errors.append(f"expected one blockquote per evidence line: {line.strip()[:80]}")
            continue
        stamp, text = parse_stamp(raw[1])
        tag = screen_tag(text) if screen is not None else ""
        if tag:
            text = text[len(tag):].strip()
            matches = screen.get(text, ()) if tag == SCREEN_TAG else ()
        else:
            matches = index.matches(text.removeprefix("[--:--]").strip())
        if not tag and stamp is not None and not _STAMP.match(raw[1])[2]:
            errors.append(f"add a space after quote timestamp [{_fmt(stamp)}]")
        nearest = min(
            ((abs(stamp - int(cue.start)), cue.start, match.offset, cue, match)
             for match in matches for cue in match.cues
             if stamp is not None and cue.start is not None),
            default=None,
            key=lambda candidate: candidate[:3],
        )
        quotes.append(Quote(raw[1], text, stamp, matches,
                            nearest[3] if nearest else None, nearest[4] if nearest else None,
                            screen=bool(tag)))
    return quotes, errors


def _cites(fields: dict, transcript: Path, *, job: bool) -> bool:
    value = fields.get("transcript_path")
    if not value:
        return False
    declared = Path(value)
    expected = transcript.resolve()
    if declared.is_absolute():
        return declared.resolve() == expected
    if (transcript.parent / declared).resolve() == expected:
        return True
    # Standalone callers also use a repository-relative --transcript and note.
    return not job and declared.resolve() == expected


def build_context(
    transcript: Path,
    note: str,
    *,
    expected_lang: str | None = None,
    confidence: float | None = None,
    job_status: str | None = None,
    job: bool = False,
    raw: str | None = None,
    screen_text: str = "",
) -> RuleContext:
    if raw is None and transcript.is_file():
        raw = transcript.read_text(encoding="utf-8-sig", errors="replace")
    gate = quality_gate.assess(raw, expected_lang=expected_lang, confidence=confidence) if raw is not None else None
    segments = transcript_segments(raw or "", transcript.with_name("segments.json"))
    note = note.lstrip("\ufeff")
    # The standalone evaluator can put its Markdown annotations above the note.
    note = re.sub(r"\A(?:# (?:expect|fixture_[a-z]+):[^\n]*\n)+", "", note)
    fields = knowledge_note.parse_frontmatter(note) or {}
    speech = "\n".join(cue.text for cue in segments)
    body, evidence, omission = delivery_evidence(_FRONTMATTER.sub("", note, count=1))
    quotes, evidence_errors = [], []
    screen_path = transcript.with_name(SCREEN_FILE)
    screen_enabled = job and screen_mode(transcript.parent) != "off"
    screen = _screen_index(screen_path) if screen_enabled else None
    if evidence is not None:
        quotes, evidence_errors = _end_quotes(evidence, TranscriptIndex(segments), screen)
    sections = delivery_sections(body)
    return RuleContext(
        transcript, note, tuple(status for status in (job_status, fields.get("job_status")) if status),
        gate, fields, segments, speech, sections, quotes, evidence_errors, omission,
        _cites(fields, transcript, job=job), screen_enabled and screen_path.is_file(),
        screen_text or "\n".join(screen or ()),
        screen_unread=job and screen_unread(_screen_status(transcript.parent)),
    )
