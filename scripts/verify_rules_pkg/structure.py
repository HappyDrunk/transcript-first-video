"""Reader-note headings, sections, and delivery structure."""

from __future__ import annotations

import re

from .patterns import (
    _FRONTMATTER, _HEADING, _EMPTY_ATX_HEADING, _SETEXT_UNDERLINE, _MARKDOWN_CODE_OR_COMMENT,
    _LIST_ITEM, _DELIVERY_TIME, DISCREPANCY_TITLE, _DISCREPANCY_TYPE2, _DISCREPANCY_TYPE3,
    _DISCREPANCY_NAME, _TABLE_SEP, _C04_START, ACTION_HEADING, CONCISE_ACTION_HEADING, _C04_END,
    _C04_MIDDLE, _CONFERENCE_LEGACY, _CONFERENCE_MAIN, _CONFERENCE_CLAIMS, EVIDENCE_HEADING,
    OMISSION_LINE,
)
from .text import (
    match_fence_open, is_fence_close, caption_correction_pair, _validate_doubt_anchor,
    _name_transcription_issue, delivery_times,
)
from .models import DeliverySection


def middle_headings(kind: str, sections: list[DeliverySection]) -> tuple[str, ...]:
    middle = _C04_MIDDLE.get(kind, ())
    if kind == "大会" and any(section.level == 2 and section.heading == _CONFERENCE_MAIN
                            for section in sections):
        return (middle[0], _CONFERENCE_MAIN)
    return middle



def _is_table_block(lines: list[str]) -> bool:
    if any(line.lstrip().startswith("|") for line in lines):
        return True
    return len(lines) >= 2 and any(_TABLE_SEP.fullmatch(line) for line in lines)


def delivery_parts(
    body: str,
    *,
    list_forms: list[bool] | None = None,
    block_contexts: list[str | None] | None = None,
    fence_parents: dict[int, int | None] | None = None,
) -> tuple[list[str], list[list[str]], bool]:
    """Split Markdown into prose paragraphs/list items and explicit callouts."""
    prose: list[str] = []
    blocks: list[list[str]] = []
    paragraph: list[str] = []
    paragraph_raw: list[str] = []
    in_list = False
    block: list[str] | None = None
    in_fence_char: str | None = None
    in_fence_len = 0
    fence_lines: list[str] = []
    last_context: str | None = None
    cited_parent: int | None = None

    def flush_paragraph() -> None:
        nonlocal paragraph, paragraph_raw, last_context, cited_parent
        if not paragraph:
            return
        text = "\n".join(paragraph)
        if delivery_times(text) and not text.startswith(">") and not _is_table_block(paragraph_raw):
            cited_parent = len(prose)
        else:
            cited_parent = None
        prose.append(text)
        if list_forms is not None:
            list_forms.append(in_list)
        last_context = None if _is_table_block(paragraph_raw) else "\n".join(paragraph_raw)
        paragraph = []
        paragraph_raw = []

    def flush_fence() -> None:
        if fence_parents is not None:
            fence_parents[len(prose)] = cited_parent
        prose.append("\n".join(fence_lines))
        if list_forms is not None:
            list_forms.append(False)

    for raw in body.splitlines():
        if in_fence_char is not None:
            fence_lines.append(raw)
            if is_fence_close(raw, in_fence_char, in_fence_len):
                flush_fence()
                fence_lines = []
                in_fence_char = None
                in_fence_len = 0
                last_context = None
            continue
        opened = match_fence_open(raw)
        if opened is not None:
            block = None
            flush_paragraph()
            in_fence_char, in_fence_len, _ = opened
            fence_lines = [raw]
            last_context = None
            continue

        line = raw.strip()
        if block is not None and line.startswith(">") and not line.lstrip("> ").startswith("[!"):
            block.append(line[1:].strip())
            continue
        block = None
        is_callout = line.startswith(">") and line.lstrip("> ").startswith("[!")
        item = _LIST_ITEM.match(line)
        if (not line or item or is_callout) and paragraph:
            flush_paragraph()
        if is_callout:
            block = [line]
            blocks.append(block)
            if block_contexts is not None:
                block_contexts.append(last_context)
        elif line:
            if not paragraph:
                in_list = item is not None
            paragraph.append(line[item.end() :] if item else line)
            paragraph_raw.append(raw.strip())
    flush_paragraph()
    if in_fence_char is not None:
        flush_fence()
    return prose, blocks, in_fence_char is not None


def markdown_headings(body: str) -> list[tuple[int, str, int, int]]:
    """Return heading levels, text, and source spans excluding the final newline."""
    masked = _MARKDOWN_CODE_OR_COMMENT.sub(
        lambda match: match[0] if match["ticks"] else re.sub(r"[^\n]", " ", match[0]), body
    )
    headings: list[tuple[int, str, int, int]] = []
    paragraph: list[str] = []
    paragraph_start = 0
    offset = 0
    for raw in masked.split("\n"):
        start = offset
        offset += len(raw) + 1
        line = raw.removesuffix("\r")
        end = start + len(line)
        stripped = line.strip()
        empty_atx = _EMPTY_ATX_HEADING.fullmatch(line)
        atx = _HEADING.fullmatch(line)
        underline = _SETEXT_UNDERLINE.fullmatch(line)
        if empty_atx:
            headings.append((len(empty_atx[1]), "", start, end))
        elif atx:
            headings.append((len(atx[1]), atx[2], start, end))
        elif underline and paragraph:
            title = "\n".join(paragraph)
            headings.append((1 if underline[1][0] == "=" else 2, title, paragraph_start, end))
        elif (stripped and not underline and not _LIST_ITEM.match(line) and not stripped.startswith(">")
              and not re.fullmatch(r"#{1,6}|[-+*]|(?:[-*_][ \t]*){3,}", stripped)
              and (paragraph or not line.expandtabs(4).startswith("    "))):
            if not paragraph:
                paragraph_start = start
            paragraph.append(stripped)
            continue
        paragraph.clear()
    return headings


def delivery_sections(body: str) -> list[DeliverySection]:
    headings = markdown_headings(body)
    headings.insert(0, (0, "", 0, 0))
    starts = [start for _, _, start, _ in headings] + [len(body)]
    sections: list[DeliverySection] = []
    for index, (level, heading, _, end) in enumerate(headings):
        section_body = body[end : starts[index + 1]]
        list_forms: list[bool] = []
        has_fence = False
        if heading == CONCISE_ACTION_HEADING:
            section_body = _MARKDOWN_CODE_OR_COMMENT.sub(
                lambda match: "" if match["comment"] else match[0], section_body
            )
            has_fence = any(match_fence_open(ln.lstrip(" \t")) is not None for ln in section_body.splitlines())
        contexts: list[str | None] = []
        fence_parents: dict[int, int | None] = {}
        prose, blocks, unclosed_fence = delivery_parts(
            section_body, list_forms=list_forms, block_contexts=contexts, fence_parents=fence_parents,
        )
        mixed_list = bool(heading == CONCISE_ACTION_HEADING and list_forms and any(list_forms) and not all(list_forms))
        sections.append(DeliverySection(
            level, heading, prose, blocks, mixed_list, has_fence or bool(fence_parents),
            tuple(contexts), fence_parents, unclosed_fence, tuple(list_forms),
        ))
    return sections


def closing_heading(sections: list[DeliverySection]) -> str:
    headings = {section.heading for section in sections if section.level == 2}
    if CONCISE_ACTION_HEADING in headings and ACTION_HEADING not in headings:
        return CONCISE_ACTION_HEADING
    return ACTION_HEADING


def _is_ordered_subsequence(items: tuple[str, ...], allowed: tuple[str, ...]) -> bool:
    cursor = 0
    for item in items:
        try:
            found = allowed.index(item, cursor)
        except ValueError:
            return False
        cursor = found + 1
    return True


def delivery_structure(sections: list[DeliverySection], kind: str) -> list[str]:
    issues: list[str] = []
    if sections[0].prose or sections[0].blocks:
        issues.append("orphan content before the first heading")
    expected_middle = middle_headings(kind, sections)
    if not expected_middle:
        issues.append("frontmatter type must be 讲座, 访谈, 大会, 演示 or 教程")
    else:
        required_prefix = _C04_START + expected_middle
        optional_tail = _C04_END + (closing_heading(sections),)
        actual = tuple(section.heading for section in sections if section.level == 2)
        if kind == "访谈" and actual[:len(_C04_START) + 1] == _C04_START + ("话题",) and "意见不一致的地方" not in actual:
            required_prefix = _C04_START + ("话题",)
        if (
            actual[:len(required_prefix)] != required_prefix
            or not _is_ordered_subsequence(actual[len(required_prefix):], optional_tail)
        ):
            expected = required_prefix + optional_tail
            issues.append(f"expected H2 sections in order: {' / '.join(expected)}")
    parent = ""
    children: list[str] = []
    middle = expected_middle
    for index, section in enumerate(sections[1:], 1):
        if section.level == 2:
            parent = section.heading
        elif section.level != 3 or parent not in middle:
            issues.append(f"unexpected heading: {section.heading}")
        elif parent in {_CONFERENCE_LEGACY, _CONFERENCE_MAIN}:
            children.append(section.heading)
        has_subheading = (
            section.level == 2 and section.heading in middle
            and index + 1 < len(sections) and sections[index + 1].level == 3
        )
        if section.level == 2 and section.heading in {"话题", _CONFERENCE_LEGACY, _CONFERENCE_MAIN} and not has_subheading:
            issues.append(f"section needs subheadings: {section.heading}")
        elif section.level == 2 and not has_subheading and not any(
            char.isalnum() for claim in section.prose if not claim.startswith(">")
            for char in _DELIVERY_TIME.sub("", claim)
        ):
            issues.append(f"empty section: {section.heading}")
        if has_subheading:
            group_end = next((i for i in range(index + 1, len(sections))
                              if sections[i].level == 2), len(sections))
            if not any(child.prose for child in sections[index:group_end]):
                issues.append(f"empty section: {section.heading}")
        if section.heading == ACTION_HEADING and len(section.prose) > 1:
            orphan = section.prose[1].splitlines()[0]
            issues.append(f"orphan text after {ACTION_HEADING}: {orphan[:80]}")
        if section.heading == CONCISE_ACTION_HEADING and (
            not 1 <= len(section.prose) <= 3 or section.blocks or section.mixed_list or section.has_fence
        ):
            issues.append(f"{CONCISE_ACTION_HEADING} needs one to three items in one form, without callouts or fenced code")
    if kind == "大会":
        legacy = _CONFERENCE_MAIN not in middle
        claims = children.count(_CONFERENCE_CLAIMS)
        if legacy and (len(children) < 2 or claims != 1 or children[-1] != _CONFERENCE_CLAIMS):
            issues.append(f"{_CONFERENCE_LEGACY} needs at least one evidence subheading followed by {_CONFERENCE_CLAIMS}")
        elif not legacy and (
            not any(child != _CONFERENCE_CLAIMS for child in children)
            or claims > 1 or (claims and children[-1] != _CONFERENCE_CLAIMS)
        ):
            issues.append(f"{_CONFERENCE_MAIN} needs topic subheadings, with {_CONFERENCE_CLAIMS} last when present")
    return issues


def delivery_evidence(body: str) -> tuple[str, str | None, str | None]:
    evidence = next(((start, end) for level, title, start, end in markdown_headings(body)
                     if level == 2 and title == EVIDENCE_HEADING), None)
    if evidence is None:
        return body, None, None
    start, end = evidence
    before = body[:start].rstrip()
    lines = before.splitlines()
    omitted = OMISSION_LINE.fullmatch(lines[-1]) if lines else None
    if omitted and omitted[1]:
        return "\n".join(lines[:-1]), body[end:], omitted[1]
    return before, body[end:], None


def caption_structure(note: str) -> tuple[str | None, list[str]]:
    body, _, omission = delivery_evidence(_FRONTMATTER.sub("", note, count=1))
    sections = delivery_sections(body)
    issues = []
    for section in sections:
        for idx, (header, *lines) in enumerate(section.blocks):
            if "字幕更正" in header and (
                not re.fullmatch(r">\s*\[!warning\]\s*字幕更正", header)
                or not any(caption_correction_pair(line) for line in lines)
            ):
                issues.append("note.md 字幕更正 needs [!warning] 字幕更正 and a 字幕写作 X，实为 Y pair")
            elif DISCREPANCY_TITLE in header:
                if not re.fullmatch(rf">\s*\[!warning\]\s*{DISCREPANCY_TITLE}", header) or not lines:
                    issues.append(f"note.md {DISCREPANCY_TITLE} needs [!warning] {DISCREPANCY_TITLE} with valid rows")
                    continue
                preceding = section.block_contexts[idx] if idx < len(section.block_contexts) else None
                for line in lines:
                    if caption_correction_pair(line) is not None or _DISCREPANCY_TYPE2.fullmatch(line) is not None:
                        continue
                    t3 = _DISCREPANCY_TYPE3.fullmatch(line)
                    if t3 is not None:
                        err = _validate_doubt_anchor(t3[1].strip(), t3[2].strip(), preceding)
                        if err:
                            issues.append(err)
                        continue
                    if name := _DISCREPANCY_NAME.fullmatch(line):
                        if err := _name_transcription_issue(name[1], preceding):
                            issues.append(err)
                        continue
                    issues.append(f"note.md {DISCREPANCY_TITLE} contains unknown line format: {line}")
    return omission, issues
