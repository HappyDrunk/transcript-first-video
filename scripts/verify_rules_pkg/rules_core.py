"""Core rules for gate status, evidence links, and note structure."""

from __future__ import annotations

import re
from itertools import chain

import knowledge_note

from .patterns import (
    QUOTE_WINDOW, _LATIN_WORD, _SENTENCE_SPLIT, _LAUNDER, _FAILED_STATUS, _ACCELERATOR_HOUR,
    _COMPOUND_NAME_BOUNDARY, _INLINE_CODE, _FENCED_CODE, _URL, _TIME_CLUSTER, _HYPHEN,
    _READER_FILLER, SCREEN_FALLBACK_NOTICE, _SCREEN_ABSENCE, _DIRECT_QUOTE, _CODE_KEYWORDS,
    MAX_TAIL_CHARS, MAX_LEAD_CHARS, ACTION_HEADING, CONCISE_ACTION_HEADING, EVIDENCE_HEADING,
    TIME_TOLERANCE, MISSING_TIMESTAMPS, _NO_DISAGREEMENT,
)
from .text import (
    term_occurs, proper_names, _content_tokens, _cross_script, delivery_times,
    prose_without_times, _extract_code_identifiers, _strip_markdown_links,
)
from .models import (
    DeliverySection, Quote, RuleContext,
)
from .structure import (
    middle_headings, delivery_structure,
)
from .corrections import (
    _spoken_tokens, _code_to_spoken_tokens,
)
from .canonical import canonical_numbers
from .context import _fmt


def r01_gate(ctx: RuleContext) -> tuple[str, bool, str]:
    """Transcript exists and passes the quality gate."""
    parts: list[str] = []
    if not ctx.exists:
        parts.append(f"missing transcript path: {ctx.transcript_path} does not exist")
    elif ctx.gate is None or not ctx.gate.passed:
        reasons = ctx.gate.reasons if ctx.gate is not None else ["unreadable transcript"]
        parts.extend(f"quality gate failed: {reason}" for reason in reasons)
    if _LAUNDER.search(ctx.note):
        usable = ctx.gate is not None and ctx.gate.passed
        if not usable:
            parts.append(
                "analyzer-laundering: the note is an essay about ASR or transcription "
                "failure without a usable transcript"
            )
        elif not ctx.quoted:
            parts.append(
                "analyzer-laundering: the note discusses ASR or transcription failure "
                "and does not quote the transcript"
            )
    if parts:
        return ("R01", False, "; ".join(parts))
    return ("R01", True, "transcript passed the quality gate")


def r15_failed_status(ctx: RuleContext) -> tuple[str, bool, str]:
    failed = {name.replace("_", "-") for name in _FAILED_STATUS} | {"not-deposited"}
    forbidden = [status for status in ctx.job_statuses
                 if status.strip().casefold().replace("_", "-") in failed]
    return _result("R15", [f"status is {status} so note.md must not be deposited" for status in forbidden],
                   "status does not forbid a note")


def _result(rule: str, issues: list[str], success: str) -> tuple[str, bool, str]:
    return (rule, not issues, "; ".join(issues) if issues else success)


def r04_quotes_verbatim(ctx: RuleContext) -> tuple[str, bool, str]:
    issues = list(ctx.evidence_errors)
    if not ctx.quotes:
        issues.append(f"{EVIDENCE_HEADING} needs at least one contiguous transcript quote")
    for quote in ctx.quotes:
        if not quote.matches:
            if quote.screen:
                issues.append(f"screen quote must match a complete [画面] line in screen.txt: {quote.raw[:100]}")
            else:
                issues.append(f"quote is not verbatim for at least {QUOTE_WINDOW} characters: {quote.raw[:100]}")
    return _result("R04", issues, "end quotes are verbatim and contiguous")


def r05_timestamps(ctx: RuleContext) -> tuple[str, bool, str]:
    if ctx.exists and not ctx.has_clock:
        return ("R05", False, MISSING_TIMESTAMPS)
    issues = []
    for quote in ctx.quotes:
        if quote.stamp is None:
            issues.append(f"missing or invalid quote timestamp: {quote.raw[:80]}")
        elif quote.matches and quote.anchor is None:
            issues.append(f"quote [{_fmt(quote.stamp)}] does not match a timed cue")
        elif quote.anchor is not None and not quote.timed:
            anchor = int(quote.anchor.start)
            delta = abs(quote.stamp - anchor)
            issues.append(f"quote [{_fmt(quote.stamp)}] is {delta}s from the cue at [{_fmt(anchor)}]")
    return _result("R05", issues, "quote stamps match the transcript")


def match_link(stamp: int, quotes: list[Quote]) -> tuple[list[Quote], str]:
    exact = [quote for quote in quotes if stamp == quote.stamp]
    if exact and sum(not quote.screen for quote in exact) <= 1:
        return exact, ""
    nearest = sorted(
        (quote for quote in quotes if abs(stamp - quote.stamp) <= TIME_TOLERANCE),
        key=lambda quote: abs(stamp - quote.stamp),
    )
    if not nearest:
        return [], "has no end quote within 15s"
    if len(nearest) > 1 and abs(stamp - nearest[0].stamp) == abs(stamp - nearest[1].stamp):
        return [], "has no unique nearest end quote"
    return nearest[:1], ""


def linked_quotes(prose: str, quotes: list[Quote]) -> list[Quote]:
    return [quote for stamp in sorted(delivery_times(prose))
            for quote in match_link(stamp, quotes)[0]]


def _with_parents(sections: list[DeliverySection]):
    parent = ""
    for section in sections[1:]:
        if section.level == 2:
            parent = section.heading
        yield parent, section


def _fixed_explanation(parent: str, claim: str) -> bool:
    return parent == "意见不一致的地方" and bool(_NO_DISAGREEMENT.fullmatch(claim))


def c04a_structure(ctx: RuleContext) -> tuple[str, bool, str]:
    fields = ctx.fields
    issues = delivery_structure(ctx.sections, fields.get("type", ""))
    issues.extend(f"{section.heading}: unclosed fenced code block (未闭合代码块围栏)"
                  for section in ctx.sections if section.unclosed_fence)
    required = ("title", "source", "channel", "published", "type", "caption_kind",
                "skill_version", "transcript_path", "tags")
    absent = [name for name in required if name not in fields
              or (not fields[name].strip() and name not in {"channel", "published"})]
    if absent:
        issues.append(f"missing frontmatter properties: {', '.join(absent)}")
    if not ctx.cited:
        issues.append(f"transcript_path must resolve to {ctx.transcript_path.as_posix()}")
    if "note_path" in fields:
        issues.append("note_path is no longer a single-note property")
    if "gate_passed" in fields and not knowledge_note._truthy(fields["gate_passed"]):
        issues.append("gate_passed must be true when supplied")
    for parent, section in _with_parents(ctx.sections):
        if parent != EVIDENCE_HEADING:
            prose = [section.heading]
            prose.extend(claim for index, claim in enumerate(section.prose)
                         if index not in section.fence_parents)
            for block in prose:
                visible = "\n".join(line for line in block.splitlines() if not line.lstrip().startswith(">"))
                clean = _DIRECT_QUOTE.sub(" ", _strip_markdown_links(_INLINE_CODE.sub(" ", visible)))
                if match := _READER_FILLER.search(clean):
                    issues.append(f"{section.heading}: 禁止在正文残留视频口播/镜头过渡语: {match[0]}")
        for index, claim in enumerate(section.prose):
            if index in section.fence_parents:
                continue
            if claim.startswith(">") or any(line.startswith("本文略去") for line in claim.splitlines()):
                issues.append(f"orphan text in {section.heading}: {claim.splitlines()[0][:80]}")
            elif knowledge_note._STUB.search(claim) or "FILL:" in claim or re.search(r"〈[^〉]+〉", claim):
                issues.append(f"placeholder text in {section.heading}: {claim.splitlines()[0][:80]}")
            elif knowledge_note.inapplicable_reason(claim) and not _fixed_explanation(parent, claim):
                issues.append(f"empty content in {section.heading}: {claim.splitlines()[0][:80]}")
    return _result("C04a", issues, "single-note properties and structure are present")


def _strip_code(text: str) -> str:
    return _INLINE_CODE.sub(" ", _FENCED_CODE.sub(" ", text))


def _code_ident_grounded(
    ident: str,
    sources: list[str],
    spoken_code_pairs: list[tuple[str, str]],
    *,
    slice_excerpts: list[str] | None = None,
) -> bool:
    spoken_scope = sources if slice_excerpts is None else slice_excerpts
    for spoken_raw, code_part in spoken_code_pairs:
        if not term_occurs(ident, code_part):
            continue
        if not any(term_occurs(spoken_raw, src) for src in spoken_scope):
            continue
        ident_tokens = _code_to_spoken_tokens(ident)
        spoken_tokens = _spoken_tokens(spoken_raw)
        if not ident_tokens or (ident_tokens <= spoken_tokens):
            return True
    if any(term_occurs(ident, src) for src in sources):
        return True
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", ident.replace(".", " ").replace("_", " "))
    if any(term_occurs(spaced, src) for src in sources):
        return True
    if "." in ident:
        parts = [part for part in ident.split(".") if len(part) >= 3 and part.casefold() not in _CODE_KEYWORDS]
        if parts and all(
            any(
                term_occurs(part, src)
                or term_occurs(re.sub(r"([a-z])([A-Z])", r"\1 \2", part.replace("_", " ")), src)
                for src in sources
            )
            for part in parts
        ):
            return True
    return False


def _split_time_clusters(claim: str) -> tuple[list[tuple[str, set[int]]], str]:
    """Split a claim into (slice_text, cluster_stamps) pairs plus any unlinked tail."""
    clusters = list(_TIME_CLUSTER.finditer(claim))
    if not clusters:
        return [], claim.strip()
    slices: list[tuple[str, set[int]]] = []
    start = 0
    for cluster in clusters:
        slices.append((claim[start:cluster.end()], delivery_times(cluster[0])))
        start = cluster.end()
    tail = claim[start:].strip()
    return slices, tail


def _has_new_verifiable_facts(text: str, ref_text: str) -> bool:
    clean = _strip_code(prose_without_times(text))
    _, nums = canonical_numbers(clean)
    if nums:
        ref_nums = canonical_numbers(ref_text)[1] if ref_text else []
        if any(not any(ref.supports(num) for ref in ref_nums) for num in nums):
            return True
    names = proper_names(clean)
    if names and any(not _grounded_term_occurs(name, ref_text) for name in names):
        return True
    code_idents = _extract_code_identifiers(text)
    if code_idents and any(not _code_ident_grounded(ident, [ref_text] if ref_text else [], []) for ident in code_idents):
        return True
    return False


def c04b_trace(ctx: RuleContext) -> tuple[str, bool, str]:
    issues = []
    stamps, used, used_screen, source_starts = set(), set(), set(), {}
    for quote in ctx.quotes:
        if quote.stamp is None or quote.screen:
            continue
        if quote.stamp in stamps:
            issues.append(f"duplicate end quote timestamp [{_fmt(quote.stamp)}]")
        stamps.add(quote.stamp)
        if quote.timed:
            first = quote.match.cues[0].start
            if first is not None:
                earlier = source_starts.setdefault(int(first), quote.stamp)
                if earlier != quote.stamp:
                    issues.append(f"end quotes starting at source second [{_fmt(first)}] need one continuous quote")
    valid = ctx.valid_quotes
    middle = middle_headings(ctx.fields.get("type"), ctx.sections)
    for parent, section in chain((("", ctx.sections[0]),), _with_parents(ctx.sections)):
        h3_evidenced_parts: list[str] = []
        for index, item in enumerate(section.prose):
            if index in section.fence_parents:
                continue
            item_slices, _ = _split_time_clusters(item)
            if item_slices:
                h3_evidenced_parts.extend(prose_without_times(sl) for sl, _ in item_slices)
        h3_evidenced = "\n".join(h3_evidenced_parts)
        first_cited_idx = next(
            (idx for idx, item in enumerate(section.prose)
             if idx not in section.fence_parents and delivery_times(item)),
            None,
        )
        for claim_idx, claim in enumerate([section.heading, *section.prose]):
            prose_idx = claim_idx - 1
            if prose_idx in section.fence_parents:
                if "⏱" in claim:
                    issues.append("fenced code block must not contain ⏱; place ⏱ on the preceding explanation paragraph")
                elif section.fence_parents[prose_idx] is None:
                    issues.append("fenced code block must follow a cited explanation paragraph with ⏱")
                continue
            is_middle_claim = parent in middle and claim != section.heading and not _fixed_explanation(parent, claim)
            times = delivery_times(claim)
            clean = prose_without_times(claim)
            if "⏱" in clean:
                issues.append(f"{section.heading}: malformed ⏱ time link")
            if not times and is_middle_claim:
                no_code = _strip_code(clean).strip()
                is_opening_lead = prose_idx == 0 and first_cited_idx is not None and first_cited_idx > 0
                exempt_lead = (
                    is_opening_lead
                    and bool(no_code)
                    and not knowledge_note.inapplicable_reason(claim)
                    and len(no_code) <= MAX_LEAD_CHARS
                    and not _has_new_verifiable_facts(claim, h3_evidenced)
                )
                if not exempt_lead:
                    issues.append(f"{section.heading}: claim is missing a ⏱ time link: {clean[:80]}")
                continue
            slices, tail = _split_time_clusters(claim)
            if is_middle_claim and tail and any(ch.isalnum() for ch in tail):
                tail_no_code = _strip_code(prose_without_times(tail)).strip()
                tail_ref = "\n".join([prose_without_times(claim[:len(claim) - len(tail)]), h3_evidenced])
                exempt_tail = (
                    len(tail_no_code) <= MAX_TAIL_CHARS
                    and not _has_new_verifiable_facts(tail, tail_ref)
                )
                if not exempt_tail:
                    issues.append(f"{section.heading}: unlinked trailing text after last ⏱: {tail[:80]}")
            for slice_text, slice_stamps in (slices or [(claim, times)]):
                slice_clean = prose_without_times(slice_text)
                for stamp in sorted(slice_stamps):
                    linked, issue = match_link(stamp, valid)
                    if issue:
                        issues.append(f"{section.heading}: ⏱ {_fmt(stamp)} {issue}")
                        continue
                    for quote in linked:
                        if quote.screen:
                            used_screen.add(quote.raw)
                            continue
                        used.add(quote.stamp)
                        if is_middle_claim and not _cross_script(slice_clean, quote.text):
                            if len(_content_tokens(slice_clean) & _content_tokens(quote.text)) < 3:
                                issues.append(f"{section.heading}: ⏱ {_fmt(stamp)} needs three shared content tokens")
    for stamp in sorted(stamps - used):
        issues.append(f"unused end quote [{_fmt(stamp)}]")
    for quote in ctx.quotes:
        if quote.screen and quote.stamp is not None and quote.raw not in used_screen:
            issues.append(f"unused screen quote [{_fmt(quote.stamp)}]: {quote.text[:80]}")
    if ctx.screen_unread:
        for section in ctx.sections:
            prose = (part for index, part in enumerate(section.prose) if index not in section.fence_parents)
            for part in chain(prose, ("\n".join(block) for block in section.blocks)):
                part = re.sub(r"(?m)^ {0,3}>[ \t]?", "", part)
                clean = _DIRECT_QUOTE.sub(" ", _strip_code(part)).replace("**", "").replace("__", "")
                for line in clean.replace(SCREEN_FALLBACK_NOTICE, " ").splitlines():
                    for hit in _SCREEN_ABSENCE.finditer(line):
                        prefix = re.split(r'[，。；！？：:,.;!?]|但是|但|不过|然而|却|可是', line[:hit.start()])[-1]
                        if re.search(r"无法判定|无法确认|无法判断|不能判定|不能确认|不确定|不代表|不表示|不等于|不说明|不意味着|并非|未必", prefix):
                            continue
                        issues.append(f"{section.heading}: 画面识别失败时勿断言视频/画面没有某内容（「{hit.group(0)}」）；改写为“口述未给出…”")
    return _result("C04b", issues, "body time links and end quotes match in both directions")


def _remove_properties(text: str, fields: dict) -> str:
    for value in sorted((fields.get(key, "") for key in ("title", "channel", "published")), key=len, reverse=True):
        if not value:
            continue
        pattern = re.escape(value)
        if re.match(r"[A-Za-z0-9]", value):
            pattern = r"(?<![A-Za-z0-9])" + pattern
        if re.search(r"[A-Za-z0-9]$", value):
            pattern += r"(?![A-Za-z0-9])"
        text = re.sub(pattern, lambda match: " " * len(match[0]), text)
    return text


def _grounding_word(match: re.Match[str]) -> str:
    word = match[0].casefold().replace("’", "'")
    if word.endswith("'s"):
        word = word[:-2]
    elif word.endswith("s'"):
        word = word[:-1]
    short_acronym_plural = len(word) == 3 and match[0][:2].isupper() and match[0][2:3] == "s"
    if (len(word) < 4 and not short_acronym_plural) or word.endswith(("ss", "us", "is")):
        return word
    if word.endswith("ies") and word[-4] not in "aeiou":
        return word[:-3] + "y"
    if word.endswith(("sses", "shes", "ches", "xes", "zzes")):
        return word[:-2]
    return word[:-1] if word.endswith("s") else word


def _grounded_term_occurs(term: str, source: str) -> bool:
    """Accept regular English plurals and possessives in the same evidence."""
    source = _ACCELERATOR_HOUR.sub(r"\1 hours", source) if term.casefold() in {"gpu", "vcpu"} else source
    term, source = (_HYPHEN.sub(" ", text) for text in (term, source))
    if term_occurs(term, source) or term_occurs(
        _LATIN_WORD.sub(_grounding_word, term), _LATIN_WORD.sub(_grounding_word, source)
    ):
        return True
    split_term = _COMPOUND_NAME_BOUNDARY.sub(" ", term)
    return " " in split_term and term_occurs(split_term, _COMPOUND_NAME_BOUNDARY.sub(" ", source))


def action_sentences(prose: str) -> list[str]:
    clean = re.sub(r"[（(]改写讲者做法[）)]", "", prose_without_times(prose))
    def mask_url(match: re.Match[str]) -> str:
        url = match[0].rstrip(".!?;")
        return " " * len(url) + match[0][len(url):]

    separators = list(_SENTENCE_SPLIT.finditer(_URL.sub(mask_url, clean)))
    starts = [0, *(match.end() for match in separators)]
    ends = [*(match.start() for match in separators), len(clean)]
    return [sentence for start, end in zip(starts, ends) if (sentence := clean[start:end].strip())]


def r13_today_step(ctx: RuleContext) -> tuple[str, bool, str]:
    closings = [section for section in ctx.sections if section.level == 2
                and section.heading in {ACTION_HEADING, CONCISE_ACTION_HEADING}]
    if not closings:
        return ("R13", True, "closing action section omitted")
    if len(closings) > 1:
        return ("R13", False, "expected at most one closing H2")
    section = closings[0]
    if section.heading == CONCISE_ACTION_HEADING:
        if not 1 <= len(section.prose) <= 3:
            return ("R13", False, f"{CONCISE_ACTION_HEADING} needs one to three items")
        for item in section.prose:
            visible = _strip_markdown_links(item)
            prose = re.sub(r"[*_`]", "", visible)
            sentences = [sentence for sentence in action_sentences(prose)
                         if any(char.isalnum() for char in sentence)]
            if not linked_quotes(visible, ctx.valid_quotes) or not 1 <= len(sentences) <= 2:
                return ("R13", False, f"{CONCISE_ACTION_HEADING} needs a supporting ⏱ link and one to two sentences per item")
        return ("R13", True, "each closing item is short and links to evidence")
    visible = _strip_markdown_links("\n".join(section.prose))
    evidence = linked_quotes(visible, ctx.valid_quotes)
    if not evidence:
        return ("R13", False, f"{ACTION_HEADING} needs a supporting ⏱ link")
    sentences = action_sentences(visible)
    if not sentences or len(sentences) > 2:
        return ("R13", False, f"{ACTION_HEADING} needs one action in at most two sentences")
    return ("R13", True, "today step is a short grounded action")
