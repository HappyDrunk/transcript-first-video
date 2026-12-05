"""Grounding and explanation rules for reader notes."""

from __future__ import annotations

import re
from itertools import chain

from .patterns import (
    _LATIN_WORD, _CJK_RUN, _QUOTED_TERM, _PARENTHESIZED_ORIGINAL, _PROPER_SKIP,
    _COMPOUND_NAME_BOUNDARY, _INLINE_CODE, _FENCED_CODE, _INLINE_LIST_ITEM, _CALLOUT,
    DISCREPANCY_TITLE, _DISCREPANCY_TYPE3, _C04_START, _OCR_DATE_SEPARATOR, _VERSIONED_ENTITY,
)
from .text import (
    _term_pattern, term_occurs, proper_names, delivery_times, prose_without_times,
    _extract_code_identifiers,
)
from .models import (
    Quote, RuleContext,
)
from .corrections import (
    _norm_ascii_digits, _discrepancy_type1_laundering_issue, spoken_code_entries,
    caption_corrections, explanation_issues,
)
from .canonical import canonical_numbers
from .context import _fmt
from .rules_core import (
    _result, match_link, _with_parents, _fixed_explanation, _code_ident_grounded,
    _split_time_clusters, _remove_properties, _grounded_term_occurs,
)


def _adjacent_screen_excerpts(quotes: list[Quote]) -> list[str]:
    """Join cited, consecutive physical screen lines at a single timestamp."""
    positions = {
        (quote.stamp, quote.anchor.start, quote.match.offset): quote.text
        for quote in quotes if quote.screen
    }
    joined, run = [], []
    previous = None
    for (stamp, anchor, line), text in sorted(positions.items()):
        if previous != (stamp, anchor, line - 1):
            if len(run) > 1:
                joined.append(" ".join(run))
            run = []
        run.append(text)
        previous = (stamp, anchor, line)
    if len(run) > 1:
        joined.append(" ".join(run))
    return joined


def c04c_grounding(ctx: RuleContext, findings: list[dict] | None = None) -> tuple[str, bool, str]:
    issues, unknown_quoted = [], {}
    quoted_findings = {}
    cursor = 0
    valid = ctx.valid_quotes
    blocks = [block for section in ctx.sections for block in section.blocks]
    speech_correction_pairs = caption_corrections(blocks, ctx.speech)
    corrections = [corrected for _, corrected in speech_correction_pairs]
    screen_corrections = caption_corrections(blocks, "", tuple(quote.text for quote in valid if quote.screen))
    spoken_code_pairs = spoken_code_entries(blocks)

    for parent, section in _with_parents(ctx.sections):
        claims = enumerate(section.prose)
        if section.level == 3:
            claims = chain(((-1, section.heading),), claims)
        for index, claim in claims:
            if _fixed_explanation(parent, claim):
                continue
            is_fence = index in section.fence_parents
            if is_fence:
                parent_index = section.fence_parents[index]
                if parent_index is None or "⏱" in claim:
                    continue
                clusters, _ = _split_time_clusters(section.prose[parent_index])
                if not clusters or not clusters[-1][1]:
                    continue
                check_units = [(claim, clusters[-1][1])]
            elif index == -1:
                times = delivery_times(claim).union(*(
                    delivery_times(item) for idx, item in enumerate(section.prose)
                    if idx not in section.fence_parents
                ))
                check_units = [(claim, times)]
            else:
                slices, _ = _split_time_clusters(claim)
                check_units = slices if slices else [(claim, set())]

            for unit_text, unit_times in check_units:
                linked = [quote for stamp in sorted(unit_times) for quote in match_link(stamp, valid)[0]]
                if unit_times and not linked:
                    continue
                evidence = linked if unit_times else valid
                numbers_by_quote = [canonical_numbers(quote.text, screen=quote.screen)[1] for quote in evidence]
                if findings is not None:
                    located = re.compile(r"\s+".join(map(re.escape, unit_text.split()))).search(ctx.note, cursor)
                    start = located.start() if located else cursor
                    line = ctx.note.count("\n", 0, start) + 1
                    if located:
                        cursor = located.end()
                    citations = [{
                        "time": _fmt(quote.stamp), "text": quote.text, "screen": quote.screen,
                        "source_line": quote.match.offset + 1 if quote.screen else None,
                        "values": [number.label for number in numbers],
                    } for quote, numbers in zip(evidence, numbers_by_quote)]

                seen_findings: set[tuple[str, str]] = set()

                def finding(kind: str, term: str, offset: int) -> dict:
                    return {"kind": kind, "term": term, "line": line, "offset": offset,
                            "section": section.heading, "claim": unit_text, "citations": citations}

                def add(kind: str, terms, offset: int | None = None) -> None:
                    if findings is not None:
                        for term in terms:
                            key = kind, term.casefold()
                            if key in seen_findings:
                                continue
                            seen_findings.add(key)
                            if offset is None:
                                pattern = re.escape(term)
                                if kind == "number":
                                    pattern = rf"(?<![\d.]){pattern}(?!(?:\d|\.\d))"
                                match = re.search(pattern, unit_text, re.IGNORECASE)
                                position = match.start() if match else 0
                            else:
                                position = offset
                            findings.append(finding(kind, term, position))

                excerpts = [quote.text for quote in evidence]
                screen_excerpts = [quote.text for quote in evidence if quote.screen]
                local_corrections = [corrected for original, corrected in screen_corrections
                                     if any(term_occurs(original, line) for line in screen_excerpts)]
                speech_excerpts = [quote.text for quote in evidence if not quote.screen]
                local_speech_pairs = [
                    (original, corrected) for original, corrected in speech_correction_pairs
                    if any(term_occurs(original, line) for line in speech_excerpts)
                ]
                speech_corrections = [corrected for _, corrected in local_speech_pairs] if is_fence else corrections
                source = excerpts + speech_corrections + local_corrections
                prose = _INLINE_LIST_ITEM.sub(r"\1 ", prose_without_times(unit_text))
                if parent == _C04_START[1]:
                    prose = _remove_properties(prose, ctx.fields)
                support = [value for numbers in numbers_by_quote for value in numbers]
                if not ctx.has_screen_file:
                    support.extend(value for excerpt in speech_corrections for value in canonical_numbers(excerpt)[1])
                # Fence info strings describe highlighting, not code facts.
                numeric_text = prose.partition("\n")[2] if is_fence else prose
                for quote in evidence:
                    if quote.screen and quote.text in numeric_text:
                        # An exact reproduction of the cited OCR text is the same date.
                        numeric_text = numeric_text.replace(quote.text, _OCR_DATE_SEPARATOR.sub(r"\1,", quote.text))
                numeric_prose, numeric_claims = canonical_numbers(numeric_text)
                missing_numbers = {
                    num_claim.label for num_claim in numeric_claims
                    if not any(value.supports(num_claim) for value in support)
                }
                missing_names = {
                    name for name in proper_names(numeric_prose)
                    if not any(_grounded_term_occurs(name, excerpt) for excerpt in source)
                }
                if missing_names:
                    # A complete, contiguous split spelling can back its name
                    # tokens. A token alone still cannot match inside a compound.
                    for excerpt in source:
                        for compound in _LATIN_WORD.findall(excerpt):
                            expanded = _COMPOUND_NAME_BOUNDARY.sub(" ", compound)
                            if expanded != compound and term_occurs(expanded, numeric_prose):
                                missing_names.difference_update(expanded.split())
                missing_code = {
                    ident for ident in _extract_code_identifiers(prose)
                    if not _code_ident_grounded(
                        ident,
                        source,
                        spoken_code_pairs,
                        slice_excerpts=excerpts if unit_times else [],
                    )
                }
                supported_originals = set()
                section_speech_pairs = caption_corrections(section.blocks, ctx.speech)
                original_speech_corrections = [
                    corrected for original, corrected in section_speech_pairs
                    if any(term_occurs(original, line) for line in speech_excerpts)
                    and _discrepancy_type1_laundering_issue(original, corrected, tuple(screen_excerpts)) is None
                ]
                original_excerpts = [
                    *excerpts, *local_corrections, *original_speech_corrections, *_adjacent_screen_excerpts(evidence),
                ]
                for match in _PARENTHESIZED_ORIGINAL.finditer(prose):
                    original = (match[1] or match[2]).strip()
                    if not re.search(r"[A-Za-z]", original) or _CJK_RUN.search(original):
                        continue
                    if any(_grounded_term_occurs(original, excerpt) for excerpt in original_excerpts):
                        supported_originals.add(match.start())
                    else:
                        issues.append(f"{section.heading}: original {original!r} is absent from the end evidence")
                        if findings is not None:
                            add("original", (original,), match.start())
                for match in _QUOTED_TERM.finditer(prose):
                    if match.end() in supported_originals:
                        continue
                    term = (match[1] or match[2]).strip()
                    if term and not term.startswith("[") and term.casefold() not in _PROPER_SKIP:
                        if not any(_grounded_term_occurs(term, excerpt) for excerpt in source):
                            unknown_quoted.setdefault(term.casefold(), term)
                            if findings is not None:
                                quoted_findings.setdefault(term.casefold(), finding("quoted", term, match.start()))
                issues.extend(f"{section.heading}: number {label!r} is absent from the end evidence"
                              for label in sorted(missing_numbers))
                issues.extend(f"{section.heading}: name {name!r} is absent from the end evidence"
                              for name in sorted(missing_names))
                issues.extend(f"{section.heading}: code identifier {ident!r} is absent from screen or 口述代码"
                              for ident in sorted(missing_code))
                add("number", sorted(missing_numbers))
                add("name", sorted(missing_names))
                add("code", sorted(missing_code))
    if len(unknown_quoted) > 2:
        issues.append(f"quoted names are absent from the end evidence: {', '.join(list(unknown_quoted.values())[:6])}")
        if findings is not None:
            findings.extend(list(quoted_findings.values())[:6])
    if findings is not None:
        findings.sort(key=lambda row: (row["line"], row["offset"]))
        for number, row in enumerate(findings, 1):
            row["id"] = f"C04c-{number:03}"
    return _result("C04c", issues, "numbers and names have end evidence")


def c04d_explanations(ctx: RuleContext) -> tuple[str, bool, str]:
    blocks = [block for section in ctx.sections for block in section.blocks]
    block_contexts = [
        section.block_contexts[idx] if idx < len(section.block_contexts) else None
        for section in ctx.sections
        for idx in range(len(section.blocks))
    ]
    cited_screen, second_sources = _correction_sources(ctx)
    corrections = caption_corrections(blocks, ctx.speech, cited_screen)
    corrected_spellings = [corrected for _, corrected in corrections]
    issues = explanation_issues(
        blocks,
        ctx.speech,
        [*corrected_spellings, *cited_screen],
        cited_screen,
        block_contexts=block_contexts,
        second_sources=second_sources,
    )
    if any("（注：" in _INLINE_CODE.sub(" ", text) for text in _body_prose(ctx)):
        issues.append("正文不得手写 （注：；请在术语块填写短释")
    issues.extend(
        "版本冲突 " + message + "，请用 原文出入 行型 3 登记说明"
        for hard_fail, message in _version_conflicts(ctx, blocks) if hard_fail
    )
    searchable = [
        (section.heading, _INLINE_CODE.sub(" ", _FENCED_CODE.sub(" ", "\n\n".join([section.heading, *section.prose]))))
        for section in ctx.sections
    ]
    for original, corrected in dict.fromkeys(corrections):
        if original == corrected:
            continue
        # For a capitalization correction, check the recorded spelling itself.
        # Lowercase identifiers such as a repository slug can be valid.
        case_only = original.casefold() == corrected.casefold()
        original_pattern = re.compile(_term_pattern(original)) if case_only else None
        corrected_pattern = re.compile(_term_pattern(corrected))
        for heading, prose in searchable:
            wrong = (original_pattern.search(prose) if original_pattern is not None
                     else term_occurs(original, corrected_pattern.sub(" ", prose)))
            if wrong:
                issues.append(f"{heading or '正文'}: incorrect caption spelling {original!r} must stay in 字幕更正")
    return _result("C04d", issues, "explanations use marked blocks")


def _correction_sources(ctx: RuleContext) -> tuple[tuple[str, ...], tuple[str, ...]]:
    cited_screen = tuple(quote.text for quote in ctx.valid_quotes if quote.screen)
    metadata = tuple(ctx.fields[key] for key in ("title", "channel") if ctx.fields.get(key))
    return cited_screen, metadata


def _body_prose(ctx: RuleContext):
    for section in ctx.sections:
        if section.heading:
            yield section.heading
        for index, claim in enumerate(section.prose):
            if index not in section.fence_parents:
                yield claim


def _version_groups(text: str) -> dict[tuple[str, str], dict[str, set[str]]]:
    versions: dict[tuple[str, str], dict[str, set[str]]] = {}
    for match in _VERSIONED_ENTITY.finditer(text):
        base, major, minor = match.groups()
        major_norm = _norm_ascii_digits(major).lstrip("0") or "0"
        minor_norm = _norm_ascii_digits(minor).lstrip("0") or "0"
        key = base.rstrip("-_").casefold(), major_norm
        versions.setdefault(key, {}).setdefault(minor_norm, set()).add(match[0])
    return versions


def _version_conflicts(ctx: RuleContext, blocks: list[list[str]]):
    prose = "\n".join(prose_without_times(text) for text in _body_prose(ctx))
    explanations = "\n".join(
        line for header, *lines in blocks
        if (callout := _CALLOUT.fullmatch(header)) and callout.groups() == ("warning", DISCREPANCY_TITLE)
        for line in lines if _DISCREPANCY_TYPE3.fullmatch(line)
    )
    covered = _version_groups(explanations)
    # Hard-FAIL ONLY when a specific claim writes a version whose own linked quotes
    # lack that version while containing a different minor version of the same entity
    # (avoids deadlocking legitimate comparisons like "Tool1.2 is faster than Tool1.1").
    contradicted_keys: set[tuple[str, str]] = set()
    valid = ctx.valid_quotes
    for section in ctx.sections:
        for index, claim in enumerate(section.prose):
            if index in section.fence_parents:
                continue
            slices, _ = _split_time_clusters(claim)
            for unit_text, unit_times in (slices or [(claim, set())]):
                if not unit_times:
                    continue
                linked = [q for stamp in sorted(unit_times) for q in match_link(stamp, valid)[0]]
                if not linked:
                    continue
                unit_vers = _version_groups(prose_without_times(unit_text))
                linked_vers = _version_groups("\n".join(q.text for q in linked))
                for key, minors in unit_vers.items():
                    q_minors = linked_vers.get(key, {}).keys()
                    uncovered_unit = minors.keys() - covered.get(key, {}).keys()
                    if q_minors and any(m not in q_minors for m in uncovered_unit):
                        contradicted_keys.add(key)

    for key, minors in _version_groups(prose).items():
        uncovered = minors.keys() - covered.get(key, {}).keys()
        if len(uncovered) >= 2:
            surfaces = sorted(set().union(*(minors[minor] for minor in uncovered)))
            yield (
                key in contradicted_keys,
                "同一实体存在未登记原文出入的版本不一致: " + "、".join(surfaces),
            )
