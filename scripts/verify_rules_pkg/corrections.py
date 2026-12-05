"""Caption corrections, source discrepancies, and terminology checks."""

from __future__ import annotations

import re
import unicodedata

from .patterns import (
    _SENTENCE_SPLIT, _EN_NUMBER_WORDS, _EN_NUMBER, _SPOKEN_DIGITS, _CALLOUT, _TERM_TITLE,
    _TERM_ALIAS_SEPARATOR, _TERM_SHORT_GLOSS, _HYPHEN, DISCREPANCY_TITLE, _DISCREPANCY_TYPE2,
    _DISCREPANCY_TYPE3, _DISCREPANCY_NAME, _AI_CREDIT, MAX_TERM_SENTENCES, MAX_TERM_CHARS,
    EDIT_DISTANCE_MAX_RATIO, EDIT_DISTANCE_MAX_CHARS,
)
from .text import (
    _english_integer, term_occurs, caption_correction_pair, _validate_doubt_anchor,
    _name_transcription_issue, _extract_code_identifiers,
)


def _levenshtein(left: str, right: str) -> int:
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)
    prev = list(range(len(right) + 1))
    for i, c1 in enumerate(left, 1):
        curr = [i]
        for j, c2 in enumerate(right, 1):
            cost = 0 if c1 == c2 else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _norm_ascii_digits(text: str) -> str:
    out: list[str] = []
    for ch in text:
        if ch in "\u2212\u2013\u2014\uff0d":
            out.append("-")
        elif ch.isdigit():
            d = unicodedata.digit(ch, None)
            out.append(str(d) if d is not None else ch)
        else:
            out.append(ch)
    return "".join(out)


def _numeric_signature(text: str) -> list[tuple[str, ...]]:
    sigs: list[tuple[str, ...]] = []
    # Preserve standalone ASCII minus (-3) and Unicode minus (X−3), without turning hyphenated tags like GPT-3 negative.
    raw_marked = re.sub(r"[\u2212\uff0d]", " -", text)
    normalized = _norm_ascii_digits(raw_marked)
    for match in re.findall(r"(?<![A-Za-z0-9])-\d+(?:[._]\d+)*|\d+(?:[._]\d+)*", normalized):
        sign = "-" if match.startswith("-") else ""
        parts = re.split(r"[._]", match[1:] if sign else match)
        norm = [parts[0].lstrip("0") or "0", *parts[1:]]
        if sign and any(part.lstrip("0") for part in norm):
            norm[0] = "-" + norm[0]
        sigs.append(tuple(norm))
    return sigs


def _expands_name_token(original: str, corrected: str) -> bool:
    orig_tokens = original.split()
    corr_tokens = corrected.split()
    if len(orig_tokens) == len(corr_tokens):
        for old_tok, new_tok in zip(orig_tokens, corr_tokens):
            old_clean = re.sub(r"[^A-Za-z0-9]", "", old_tok)
            new_clean = re.sub(r"[^A-Za-z0-9]", "", new_tok)
            if (
                old_clean
                and new_clean.casefold() != old_clean.casefold()
                and len(new_clean) - len(old_clean) >= 3
                and len(new_clean) >= 1.5 * len(old_clean)
            ):
                return True
    a, b = map(_normalized_correction, (original, corrected))
    if a and a != b and len(b) - len(a) >= 3 and len(b) >= 1.5 * len(a):
        return True
    return False


def _normalized_correction(text: str) -> str:
    return re.sub(r"[\s_\-'\"`]+", "", text).casefold()


def _secondary_asr_variant(original: str, corrected: str) -> bool:
    # Only allow single-token established targets (e.g. "chache BT" -> "ChatGPT"),
    # never multi-word personal-name swaps, signed number changes, or whole-word expansions.
    if len(corrected.split()) != 1:
        return False
    if _numeric_signature(original) != _numeric_signature(corrected) or _expands_name_token(original, corrected):
        return False
    a, b = map(_normalized_correction, (original, corrected))
    distance = _levenshtein(a, b)
    return distance <= 4 and distance / max(len(a), len(b), 1) <= 0.50


def _discrepancy_type1_laundering_issue(
    original: str,
    corrected: str,
    second_sources: tuple[str, ...] = (),
) -> str | None:
    orig_nums = _numeric_signature(original)
    corr_nums = _numeric_signature(corrected)
    if orig_nums != corr_nums:
        # Allow homophone number-to-word only for standalone spoken integer tokens (not version tags like v10),
        # OR pure punctuation re-segmentation of the exact same digit sequence backed by a second source (e.g. 1990 -> 1/9/90 on slide).
        homophone_ok = (
            len(orig_nums) == 1
            and len(orig_nums[0]) == 1
            and orig_nums[0][0].isdigit()
            and len(orig_nums[0][0]) <= 3
            and not corr_nums
            and bool(re.search(rf"(?<![A-Za-z0-9_.\-]){orig_nums[0][0]}(?![A-Za-z0-9_.\-])", original))
            and any(word in corrected.casefold() for word, val in _EN_NUMBER_WORDS.items() if val == int(orig_nums[0][0]))
        )
        same_digits_backed = (
            "".join(re.findall(r"\d", _norm_ascii_digits(original))) == "".join(re.findall(r"\d", _norm_ascii_digits(corrected)))
            and sum(s[0].startswith("-") for s in orig_nums) == sum(s[0].startswith("-") for s in corr_nums)
            and bool(orig_nums)
            and any(src and term_occurs(corrected, src) for src in second_sources)
        )
        if not homophone_ok and not same_digits_backed:
            return (
                f"原文出入 行型 1 数字/版本不一致 ({original!r} -> {corrected!r})，"
                "禁止静默更正，请升级为行型 3（存疑｜「…」｜…）"
            )
    else:
        orig_words = [m.group() for m in _EN_NUMBER.finditer(original)]
        corr_words = [m.group() for m in _EN_NUMBER.finditer(corrected)]
        if (orig_words or corr_words) and (
            [_english_integer(w) for w in orig_words] != [_english_integer(w) for w in corr_words]
        ):
            return (
                f"原文出入 行型 1 英文数词不一致 ({original!r} -> {corrected!r})，"
                "禁止静默更正，请升级为行型 3（存疑｜「…」｜…）"
            )
    a, b = map(_normalized_correction, (original, corrected))
    if a == b:
        return None
    if any(src and term_occurs(corrected, src) for src in second_sources):
        return None
    dist = _levenshtein(a, b)
    if dist > EDIT_DISTANCE_MAX_CHARS and dist / max(len(a), len(b), 1) > EDIT_DISTANCE_MAX_RATIO:
        return (
            f"原文出入 行型 1 专名改动超限且无第二来源 ({original!r} -> {corrected!r})，"
            "请升级为行型 3（存疑｜「…」｜…）"
        )
    if _expands_name_token(original, corrected):
        return (
            f"原文出入 行型 1 疑似补全未核实专名 ({original!r} -> {corrected!r})，"
            "无第二来源依据，请升级为行型 3（存疑｜「…」｜…）"
        )
    return None


def _term_sentences(text: str) -> list[str]:
    clean = _AI_CREDIT.sub("", text).strip()
    if not clean:
        return []
    parts = [part.strip() for part in _SENTENCE_SPLIT.split(clean) if any(ch.isalnum() for ch in part)]
    return parts


def _term_definition(lines: list[str]) -> tuple[list[str], list[str]]:
    glosses, definition = [], []
    for line in lines:
        match = _TERM_SHORT_GLOSS.fullmatch(line)
        if match:
            glosses.append(match[1].strip())
        else:
            definition.append(line)
    return glosses, definition or glosses


def spoken_code_entries(blocks: list[list[str]]) -> list[tuple[str, str]]:
    """Return (spoken_original, code_text) pairs from 原文出入 Type 2 rows."""
    entries: list[tuple[str, str]] = []
    for header, *lines in blocks:
        match = _CALLOUT.fullmatch(header)
        if match is None or match.groups() != ("warning", DISCREPANCY_TITLE):
            continue
        for line in lines:
            row = _DISCREPANCY_TYPE2.fullmatch(line)
            if row:
                entries.append((row[1].strip(), row[2].strip()))
    return entries


def _spoken_tokens(text: str) -> set[str]:
    tokens = {tok.casefold() for tok in re.findall(r"[A-Za-z0-9]+", text)}
    for digit, word in enumerate(_SPOKEN_DIGITS):
        if word in tokens:
            tokens.add(str(digit))
    return tokens


def _code_to_spoken_tokens(code_text: str) -> set[str]:
    text = code_text.strip().strip("`")
    for op, spoken in (
        ("+=", " plus equals "), ("-=", " minus equals "), ("==", " equals "),
        ("!=", " not equals "), (">=", " greater equals "), ("<=", " less equals "),
        ("->", " arrow "), ("=>", " arrow "), (".", " dot "), ("/", " slash "),
        (":", " colon "), ("_", " "),
    ):
        text = text.replace(op, spoken)
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    tokens = {tok.casefold() for tok in re.findall(r"[A-Za-z0-9]+", text)}
    connectors = {"dot", "plus", "minus", "equals", "not", "greater", "less", "arrow", "slash", "colon"}
    ident_tokens = tokens - connectors
    return ident_tokens or tokens


def _spoken_code_readback_mismatch(spoken_raw: str, code_part: str) -> bool:
    spoken_tokens = _spoken_tokens(spoken_raw)
    if not spoken_tokens:
        return False
    idents = _extract_code_identifiers(f"`{code_part.strip('`')}`")
    if idents:
        for ident in idents:
            ident_tokens = _code_to_spoken_tokens(ident)
            if ident_tokens and not (ident_tokens <= spoken_tokens):
                return True
    code_tokens = _code_to_spoken_tokens(code_part)
    if not code_tokens:
        return False
    return not (code_tokens <= spoken_tokens)


def caption_corrections(
    blocks: list[list[str]], transcript: str, screen: tuple[str, ...] = (),
) -> list[tuple[str, str]]:
    """Return corrections backed by the transcript or cited trusted screen text."""
    corrections: list[tuple[str, str]] = []
    for header, *lines in blocks:
        match = _CALLOUT.fullmatch(header)
        if match is None or match.groups() not in {("warning", "字幕更正"), ("warning", DISCREPANCY_TITLE)}:
            continue
        for line in lines:
            pair = caption_correction_pair(line)
            sources = screen if line.startswith("画面") else (transcript,)
            if pair and any(term_occurs(pair[0], source) for source in sources):
                corrections.append(pair)
    return corrections


def explanation_issues(
    blocks: list[list[str]],
    transcript: str,
    corrections: list[str],
    screen: tuple[str, ...] = (),
    *,
    block_contexts: list[str | None] | None = None,
    second_sources: tuple[str, ...] = (),
) -> list[str]:
    issues: list[str] = []
    sources = [_HYPHEN.sub(" ", text) for text in (transcript, *corrections)]
    evidence = (*screen, *second_sources)
    discrepancy_blocks = [
        block for block in blocks
        if (callout := _CALLOUT.fullmatch(block[0])) and callout.groups() == ("warning", DISCREPANCY_TITLE)
    ]
    established_targets = {
        corrected.casefold()
        for original, corrected in caption_corrections(discrepancy_blocks, transcript, screen)
        if _discrepancy_type1_laundering_issue(original, corrected, evidence) is None
    }
    for idx, (header, *lines) in enumerate(blocks):
        match = _CALLOUT.fullmatch(header)
        if match is None:
            issues.append(f"unknown explanation block: {header}")
            continue
        kind, title = match.groups()
        term = _TERM_TITLE.fullmatch(title)
        if kind == "note" and term and term[1].strip():
            word = term[1].strip()
            aliases = _TERM_ALIAS_SEPARATOR.split(_HYPHEN.sub(" ", word))
            if not any(term_occurs(alias, source) for alias in map(str.strip, aliases) if alias for source in sources):
                hint = "（英文文稿请写成「术语：中文（English）」，括号内英文按词匹配文稿或更正结果（可用规范大小写与连字符））"
                letters = sum(ch.isalpha() for ch in transcript)
                if not re.search(r"[A-Za-z]", word) and 2 * len(re.findall(r"[A-Za-z]", transcript)) > letters:
                    hint += " 英文文稿术语标题缺少原文英文别名"
                issues.append(f"term {word!r} is absent from the transcript{hint}")
            if "⏱" in header or any("⏱" in ln for ln in lines):
                issues.append(f"term {word!r} block must not contain ⏱ time markers")
            glosses, definition = _term_definition(lines)
            if len(glosses) > 1 or any(
                not gloss or len(gloss) > 16 or re.search(r"[\d⏱）)]", _norm_ascii_digits(gloss))
                or _AI_CREDIT.search(gloss) for gloss in glosses
            ):
                issues.append(f"term {word!r} 短释限一条、1–16 字，禁用数字、⏱、右括号及补充署名")
            joined_term = _AI_CREDIT.sub("", " ".join(definition)).strip()
            if len(joined_term) > MAX_TERM_CHARS:
                issues.append(f"term {word!r} block exceeds {MAX_TERM_CHARS} characters ({len(joined_term)})")
            if len(_term_sentences(" ".join(definition))) > MAX_TERM_SENTENCES:
                issues.append(f"term {word!r} block exceeds {MAX_TERM_SENTENCES} sentences")
        elif kind == "tip":
            issues.append("[!tip] analogy blocks are retired; explain in prose or 术语")
        elif kind == "warning" and title == "字幕更正":
            matched_pairs = caption_corrections([[header, *lines]], transcript, screen)
            if not matched_pairs:
                issues.append("字幕更正 needs the original spelling from the transcript and its correction")
            else:
                for orig, corr in matched_pairs:
                    launder = _discrepancy_type1_laundering_issue(orig, corr, (*screen, *second_sources))
                    if launder:
                        issues.append(launder)
        elif kind == "warning" and title == DISCREPANCY_TITLE:
            if not lines:
                issues.append("原文出入 block cannot be empty")
                continue
            preceding = block_contexts[idx] if block_contexts is not None and idx < len(block_contexts) else None
            for line in lines:
                pair = caption_correction_pair(line)
                if pair is not None:
                    src = screen if line.startswith("画面") else (transcript,)
                    if not any(term_occurs(pair[0], s) for s in src):
                        issues.append(f"原文出入 行型 1 缺少原材依据: {pair[0]!r}")
                    else:
                        original, corrected = pair
                        launder = _discrepancy_type1_laundering_issue(original, corrected, evidence)
                        if launder and not (
                            corrected.casefold() in established_targets and _secondary_asr_variant(original, corrected)
                        ):
                            issues.append(launder)
                    continue
                t2 = _DISCREPANCY_TYPE2.fullmatch(line)
                if t2 is not None:
                    spoken_raw = t2[1].strip()
                    if not term_occurs(spoken_raw, transcript):
                        issues.append(f"原文出入 口述代码原词未在字幕中找到: {spoken_raw!r}")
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
                issues.append(f"原文出入 contains unknown line format: {line}")
        else:
            issues.append(f"unknown explanation block: {header}")
    return issues
