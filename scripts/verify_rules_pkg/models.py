"""Data models for verified notes and their evidence."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import quality_gate

from .patterns import TIME_TOLERANCE


@dataclass
class DeliverySection:
    level: int
    heading: str
    prose: list[str]
    blocks: list[list[str]]
    mixed_list: bool = False
    has_fence: bool = False
    block_contexts: tuple[str | None, ...] = ()
    fence_parents: dict[int, int | None] = field(default_factory=dict)
    unclosed_fence: bool = False
    list_forms: tuple[bool, ...] = ()


@dataclass(frozen=True)
class QuoteMatch:
    # Character offset for speech, physical line index for screen evidence.
    offset: int
    cues: tuple[quality_gate.Segment, ...]


@dataclass(frozen=True)
class Quote:
    raw: str
    text: str
    stamp: int | None
    matches: tuple[QuoteMatch, ...]
    anchor: quality_gate.Segment | None
    match: QuoteMatch | None
    screen: bool = False

    @property
    def timed(self) -> bool:
        return (
            self.anchor is not None and self.stamp is not None
            and abs(self.stamp - int(self.anchor.start)) <= TIME_TOLERANCE
        )


@dataclass
class RuleContext:
    transcript_path: Path
    note: str
    job_statuses: tuple[str, ...]
    gate: quality_gate.GateResult | None
    fields: dict
    segments: list[quality_gate.Segment]
    speech: str
    sections: list[DeliverySection]
    quotes: list[Quote]
    evidence_errors: list[str]
    omission: str | None
    cited: bool
    has_screen_file: bool = False
    screen_text: str = ""
    screen_unread: bool = False

    @property
    def exists(self) -> bool:
        return self.gate is not None

    @property
    def quoted(self) -> bool:
        return any(quote.matches for quote in self.quotes)

    @property
    def has_clock(self) -> bool:
        return any(cue.start is not None for cue in self.segments)

    @property
    def valid_quotes(self) -> list[Quote]:
        return [quote for quote in self.quotes if quote.timed]


@dataclass(frozen=True)
class NumberRange:
    low: float
    high: float


@dataclass(frozen=True)
class NumericValue:
    kind: str
    value: int | tuple[int, ...] | NumberRange
    label: str

    def supports(self, claim: NumericValue) -> bool:
        if claim.kind == "count_range":
            return ((self.kind == claim.kind and self.value == claim.value)
                    or (self.kind == "open_count" and self.value == claim.value.low))
        if self.kind == "approximate_count" and (
            not isinstance(claim.value, NumberRange) or claim.value.low == claim.value.high
        ):
            return False
        if {self.kind, claim.kind} == {"year", "bare_year"}:
            return self.value == claim.value
        source_value = NumberRange(self.value, self.value) if self.kind == "bare_year" else self.value
        claim_value = NumberRange(claim.value, claim.value) if claim.kind == "bare_year" else claim.value
        if isinstance(source_value, NumberRange) and isinstance(claim_value, NumberRange):
            if self.kind == "count_range":
                return any(claim_value.low <= endpoint <= claim_value.high
                           for endpoint in (source_value.low, source_value.high))
            return source_value.low <= claim_value.high and source_value.high >= claim_value.low
        # Older notes can already cite a literal number for their version label.
        if isinstance(source_value, NumberRange) and claim.kind == "version" and isinstance(claim_value, int):
            return source_value.low <= claim_value <= source_value.high
        return self.kind == claim.kind and self.value == claim.value
