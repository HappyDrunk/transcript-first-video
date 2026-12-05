"""Ordered verification rules and result formatting."""

from __future__ import annotations

from .models import RuleContext
from .rules_core import (
    r01_gate, r15_failed_status, r04_quotes_verbatim, r05_timestamps, c04a_structure,
    c04b_trace, r13_today_step,
)
from .grounding import (
    c04c_grounding, c04d_explanations,
)


RULES = (r01_gate, r04_quotes_verbatim, r05_timestamps, r13_today_step,
         r15_failed_status, c04a_structure, c04b_trace, c04c_grounding, c04d_explanations)


def run_rules(ctx: RuleContext, c04c: list[dict] | None = None) -> list[tuple[str, bool, str]]:
    return [c04c_grounding(ctx, c04c) if rule is c04c_grounding else rule(ctx) for rule in RULES]


def failure_lines(results: list[tuple[str, bool, str]]) -> list[str]:
    return [f"{rule_id} FAIL: {message}" for rule_id, ok, message in results if not ok]
