"""Reader-facing warnings for note verification."""

from __future__ import annotations

import re
import unicodedata

from .patterns import (
    _INLINE_CODE, _DELIVERY_TIME, _TIME_CLUSTER, _CALLOUT, _TERM_TITLE, DISCREPANCY_TITLE,
    _DISCREPANCY_TYPE3, _AI_CREDIT, _FENCE_OPEN, _MARKDOWN_LINK_SPAN, _DIRECT_QUOTE,
    MAX_CLUSTER_ANCHORS, MAX_SLICE_CHARS, TERM_COUNT_WARN_THRESHOLD, _ENGLISH_WORD,
    _SCREEN_NARRATION, _UNIT, _METRIC, _ORDINAL, _ASR_CANDIDATE, _HAN, _CAPITALIZED_TITLE,
    _ENGLISH_PHRASE, _ENGLISH_QUANTITY, _PERCENTAGE, _PERCENT_RANGE, _SCREEN_ASSIGNMENT,
    _IDENTIFIER,
)
from .text import (
    term_occurs, prose_without_times, _strip_markdown_links,
)
from .models import RuleContext
from .structure import (
    middle_headings, _is_table_block,
)
from .corrections import (
    _norm_ascii_digits, _discrepancy_type1_laundering_issue, spoken_code_entries,
    _spoken_code_readback_mismatch,
)
from .rules_core import (
    _with_parents, _fixed_explanation, _strip_code, _split_time_clusters,
)
from .grounding import (
    _correction_sources, _body_prose, _version_conflicts,
)


def _reader_r2_warnings(ctx: RuleContext):
    for claim in _body_prose(ctx):
        clean = _INLINE_CODE.sub(" ", prose_without_times(claim))
        percentages = list(_PERCENTAGE.finditer(_norm_ascii_digits(clean)))
        if any(
            ("." in left[1]) != ("." in right[1])
            and not _PERCENT_RANGE.fullmatch(clean[left.end():right.start()])
            and not (right[1].startswith(("-", "\u2212")) and clean[left.end():right.start()].strip() == "")
            and 0 < abs(float(left[1].replace("\u2212", "-")) - float(right[1].replace("\u2212", "-"))) <= 1.0
            for index, left in enumerate(percentages) for right in percentages[index + 1:]
        ):
            yield "约数并列 WARN: 同段出现接近的整数与小数百分比，请核对指标口径"
            break

    pending = {name.casefold(): name for name in _SCREEN_ASSIGNMENT.findall(ctx.screen_text)
               if re.search(r"[0-9_]", name)}
    steps, reuse = [], []
    for parent, section in _with_parents(ctx.sections):
        for index, claim in enumerate(section.prose):
            is_fence = index in section.fence_parents
            text = claim.partition("\n")[2] if is_fence else prose_without_times(claim)
            if pending:
                for match in _IDENTIFIER.finditer(text):
                    if (name := pending.pop(match[0].casefold(), None)) and not is_fence:
                        tail = text[match.end():].lstrip()
                        if not tail.startswith("="):
                            yield f"标识符未铺垫 WARN: 正文首次出现 {name!r}，请交代来历"
            if ctx.fields.get("type") == "教程" and not is_fence:
                if parent == "操作步骤":
                    steps.extend(match[0].strip("`").strip() for match in _INLINE_CODE.finditer(text))
                elif parent == "可复用做法":
                    reuse.extend(match[0].strip("`").strip() for match in _INLINE_CODE.finditer(text))
    if len(reuse) >= 2 and 2 * sum(span in set(steps) for span in reuse) >= len(reuse):
        yield "做法重复 WARN: 可复用做法重复操作步骤中的命令，请保留新增检查或判断条件"


def _reader_warnings(ctx: RuleContext, blocks: list[list[str]]) -> list[str]:
    result: list[str] = []
    review = "（已过检，交复核裁定）"
    discrepancies = [
        line for header, *lines in blocks
        if (callout := _CALLOUT.fullmatch(header)) and callout.groups() == ("warning", DISCREPANCY_TITLE)
        for line in lines
    ]
    screen, metadata = _correction_sources(ctx)
    doubts = [match for line in discrepancies if (match := _DISCREPANCY_TYPE3.fullmatch(line))]
    for match in doubts:
        anchor, explanation = (part.strip() for part in match.groups())
        words = list(_ASR_CANDIDATE.finditer(explanation))
        candidates = [word[0].rstrip(".") for word in words]
        candidates.extend(
            explanation[left.start():right.end()].rstrip(".")
            for left, right in zip(words, words[1:]) if explanation[left.end():right.start()].isspace()
        )
        for candidate in candidates:
            if (candidate.casefold() != anchor.casefold()
                    and not term_occurs(candidate, ctx.speech)
                    and _discrepancy_type1_laundering_issue(anchor, candidate, (*screen, *metadata)) is None):
                result.append(f"存疑可降级 WARN: {anchor!r} 可复核为 {candidate!r}（已过检，交复核裁定，勿为 WARN 改稿）")
                break
    if len(doubts) > 3:
        result.append(f"存疑密度 WARN: 全篇共 {len(doubts)} 条存疑"
                      "（建议 ≤3 条，请复核是否将同音 ASR 错词误标为存疑；已过检，交复核裁定）")

    middle = middle_headings(ctx.fields.get("type"), ctx.sections)
    narration_count = 0
    prose: list[str] = []
    language_parts: list[str] = []
    metric_counts: dict[str, int] = {}
    for parent, section in _with_parents(ctx.sections):
        parts: list[str] = []
        single_sentence_run = 0
        max_single_sentence_run = 0
        for index, claim in enumerate(section.prose):
            if index in section.fence_parents:
                single_sentence_run = 0
                opening, _, content = claim.partition("\n")
                fence = _FENCE_OPEN.match(opening)
                if opening[fence.end():].strip().casefold() in {"", "text", "txt", "markdown", "md"}:
                    if not section.unclosed_fence or index != len(section.prose) - 1:
                        content = content.rpartition("\n")[0]
                    han = len(_HAN.findall(content))
                    if han >= 15 and 2 * han > len(re.sub(r"\s", "", content)):
                        result.append(f"围栏滥用 WARN: {section.heading} 的代码围栏疑似包裹中文正文{review}")
                continue
            clean = prose_without_times(claim)
            clean = "\n".join(line for line in clean.splitlines() if not line.lstrip().startswith(">"))
            parts.append(_INLINE_CODE.sub(" | ", clean))
            if not _fixed_explanation(parent, claim):
                language_parts.append(parts[-1])
            stripped_claim = clean.strip()
            is_list_item = index < len(section.list_forms) and section.list_forms[index]
            if (not stripped_claim
                    or is_list_item
                    or stripped_claim.startswith("本文略去")
                    or _is_table_block(stripped_claim.splitlines())
                    or any(ln.lstrip().startswith("|") for ln in stripped_claim.splitlines())):
                single_sentence_run = 0
            else:
                sentence_ends = len(re.findall(r"[。！？!?]+|(?<!\d)\.(?!\d)(?=\s|$|[”’\"'])", parts[-1]))
                if sentence_ends <= 1:
                    single_sentence_run += 1
                    if single_sentence_run > max_single_sentence_run:
                        max_single_sentence_run = single_sentence_run
                else:
                    single_sentence_run = 0
        text = "\n".join(parts)
        if section.heading == "这场在谈什么、谁":
            published = (ctx.fields.get("published") or "").strip()
            if (re.fullmatch(r"\d{4}-\d{2}-\d{2}", published)
                    and re.search(rf"(?<![A-Za-z0-9_-]){re.escape(published)}(?![A-Za-z0-9_-])", text)):
                result.append(f"文头复读 WARN: 「这场在谈什么、谁」复述了文头已有的发布日期，请直接交代讲者、主题与前提{review}")
        if parent in middle and section.level == 3 and max_single_sentence_run >= 3:
            result.append(f"碎段 WARN: {section.heading} 连续 {max_single_sentence_run} 个单句短段，请将因果连贯的句子合为自然段{review}")
        if section.heading:
            prose.append(_INLINE_CODE.sub(" ", prose_without_times(section.heading)))
        prose.append(text)
        if parent in middle:
            narration_count += sum(
                len(_SCREEN_NARRATION.findall(_DIRECT_QUOTE.sub(" ", _strip_markdown_links(part))))
                for part in parts
            )
            if section.level == 3:
                for metric in sorted({number + unit for number, unit in _METRIC.findall(text)}):
                    metric_counts[metric] = metric_counts.get(metric, 0) + 1
    if narration_count > 2:
        result.append(
            f"表达 WARN: 正文出现 {narration_count} 处“画面/幻灯片写明”式机器转述"
            "（建议 ≤2 处，口语与画面合一直接陈述；已过检，交复核裁定）"
        )
    text = "\n".join(prose)
    units = set(_UNIT.findall(text))
    if any({f"{scale}B", f"{scale}iB"} <= units for scale in "KMG"):
        result.append("单位混用 WARN: 正文混用十进制与二进制单位（如 KB/KiB），请核对并统一口径" + review)
    repeated = [metric for metric, count in metric_counts.items() if count >= 3]
    if repeated:
        result.append("重复指标 WARN: 同一量化指标跨 ≥3 个小节重复出现: " + "、".join(repeated) + review)

    for match in _ORDINAL.finditer(text):
        noun = match[1]
        earlier = text[:match.start()]
        # A continuous Han run can include the verb after the noun.
        if not any(noun[:length] in earlier for length in range(len(noun), 1, -1)):
            result.append(f"序数未铺垫 WARN: 正文首次直接出现“{match[0]}”，前文未铺垫“{noun}”{review}")

    result.extend("版本冲突 WARN: " + message + review
                  for cited, message in _version_conflicts(ctx, blocks) if not cited)
    result.extend(_reader_r2_warnings(ctx))

    language_parts = [_MARKDOWN_LINK_SPAN.sub(" | ", part) for part in language_parts]
    language_text = "\n".join(language_parts)
    han = len(_HAN.findall(language_text))
    heading_han = sum(len(_HAN.findall(section.heading)) for section in ctx.sections)
    # Standard Chinese headings count toward sample size but do not determine the language.
    if han + heading_han >= 40 and han > len(_ENGLISH_WORD.findall(language_text)):
        for part in language_parts:
            clean = re.sub(r'[“"][^”"\n]*[”"]', " | ", part)
            clean = _CAPITALIZED_TITLE.sub(" | ", clean)
            match = _ENGLISH_QUANTITY.search(clean) or _ENGLISH_PHRASE.search(clean)
            if match:
                result.append(f"中英混杂 WARN: 中文正文残留未翻译英文短语/时间表达: {match[0]}{review}")
                break
    return result


def warnings(ctx: RuleContext) -> list[str]:
    result: list[str] = []
    blocks = [block for section in ctx.sections for block in section.blocks]
    result.extend(_reader_warnings(ctx, blocks))
    seen_terms: set[str] = set()
    dup_terms: list[str] = []
    for block in blocks:
        m = _CALLOUT.fullmatch(block[0])
        if m is None or m[1] != "note":
            continue
        term = _TERM_TITLE.fullmatch(m[2])
        if term is None:
            continue
        label = _AI_CREDIT.sub("", prose_without_times(term[1])).strip()
        norm = " ".join(label.split()).casefold()
        if norm in seen_terms:
            dup_terms.append(label)
        else:
            seen_terms.add(norm)
    if len(seen_terms) > TERM_COUNT_WARN_THRESHOLD:
        result.append(
            f"术语数 WARN: 全篇共 {len(seen_terms)} 条去重术语块（建议 ≤{TERM_COUNT_WARN_THRESHOLD} 条，请复核精简）"
        )
    if dup_terms:
        result.append(f"术语重复 WARN: 同名术语重复定义（渲染器仅保留首次）: {', '.join(dup_terms[:5])}")
    for spoken_raw, code_part in spoken_code_entries(blocks):
        if _spoken_code_readback_mismatch(spoken_raw, code_part):
            result.append(f"原文出入 WARN: 口述代码反向读回不一致 ({spoken_raw!r} vs {code_part!r})")
    middle = middle_headings(ctx.fields.get("type"), ctx.sections)
    for parent, section in _with_parents(ctx.sections):
        if parent not in middle:
            continue
        for index, claim in enumerate(section.prose):
            if index in section.fence_parents or _fixed_explanation(parent, claim):
                continue
            for cluster in _TIME_CLUSTER.finditer(claim):
                marker_count = len(_DELIVERY_TIME.findall(cluster[0]))
                if marker_count > MAX_CLUSTER_ANCHORS:
                    result.append(
                        f"簇分片 WARN: {section.heading} 单簇包含 {marker_count} 个 ⏱"
                        "（信息性提示，不要为此拆开因果段）"
                    )
            slices, _ = _split_time_clusters(claim)
            for slice_text, _ in slices:
                slice_len = len(_strip_code(prose_without_times(slice_text)).strip())
                if slice_len > MAX_SLICE_CHARS:
                    result.append(
                        f"簇分片 WARN: {section.heading} 单片去代码长度 {slice_len} 字"
                        "（信息性提示，不要为此拆开因果段）"
                    )
    if ctx.gate is None:
        return result
    lang = ctx.gate.metrics["expected_lang"]
    if lang and lang.split("-")[0] != "en":
        return result
    if ctx.gate.metrics["latin_ratio"] < 0.70:
        return result
    prose = "\n".join(
        prose_without_times(part) for section in ctx.sections
        for part in [section.heading, *section.prose] if not part.startswith(">")
    )
    han = sum(
        char == "〇" or unicodedata.name(char, "").startswith(("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-"))
        for char in prose
    )
    speech = "".join(char for char in unicodedata.normalize("NFKD", ctx.speech)
                     if not unicodedata.combining(char))
    words = len(_ENGLISH_WORD.findall(speech))
    if han * 5 > words * 6:
        result.append(f"长度 WARN: 中文正文 {han} 个汉字，超过英文文稿 {words} 词的 1.2 倍")
    return result
