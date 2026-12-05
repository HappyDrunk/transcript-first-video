"""Text, number, and markup helpers for note verification."""

from __future__ import annotations

import re

from .patterns import (
    _ZH_NUMBER, _ZH_FUZZY, _ZH_FUZZY_NORMALIZE, _LATIN_WORD, _CJK_RUN, _BOOK, _EN_STOP,
    _PROPER_SKIP, _EN_NUMBER_WORDS, _EN_MAGNITUDE, _INLINE_CODE, _FENCED_CODE,
    _EN_SOURCE_NUMBER, _EN_PLUS_SCALE, _EN_NUMBER, _SPOKEN_DIGITS, _SPOKEN_HALF, _MIXED_DECIMAL,
    _SPOKEN_DECIMAL, _DELIVERY_TIME, _CAPTION_CORRECTION, _CORRECTION_TARGET,
    _CORRECTION_QUOTES, _FENCE_OPEN, _CODE_IDENT, _CODE_KEYWORDS, MAX_DOUBT_CHARS,
    _NAMED_ZH_TERM, _EN_MONTHS, _MONTH, _DAY_BEFORE_MONTH, _MONTH_DATE_BEFORE,
    _MONTH_DATE_AFTER, _CAPITALIZED_FOLLOWING_WORD,
)


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _fold(text: str) -> str:
    return _compact(text).casefold()


def _chinese_integer(text: str) -> int:
    digits = {
        "\u96f6": 0, "\u3007": 0, "\u4e00": 1, "\u4e8c": 2,
        "\u4e24": 2, "\u5169": 2, "\u4e09": 3, "\u56db": 4, "\u4e94": 5,
        "\u516d": 6, "\u4e03": 7, "\u516b": 8, "\u4e5d": 9,
    }
    if not any(char in "\u5341\u767e\u5343\u4e07\u842c\u4ebf\u5104" for char in text):
        return int("".join(str(digits[char]) for char in text))
    total = section = pending = 0
    for char in text:
        if char in digits:
            pending = digits[char]
        elif char in "\u5341\u767e\u5343":
            unit = {"\u5341": 10, "\u767e": 100, "\u5343": 1000}[char]
            section += (pending or 1) * unit
            pending = 0
        elif char in "\u4e07\u842c":
            total += (section + pending) * 10_000
            section = pending = 0
        elif char in "\u4ebf\u5104":
            total = (total + section + pending) * 100_000_000
            section = pending = 0
    return total + section + pending


def _english_integer(text: str) -> float:
    total = section = 0
    words = re.findall(r"[a-z]+", text.casefold())
    middle = len(words) // 2
    if words[:middle] == words[middle:]:
        words = words[:middle]
    for index, word in enumerate(words):
        if index and word == words[index - 1]:
            continue
        if word == "and":
            continue
        if word in _EN_NUMBER_WORDS:
            section += _EN_NUMBER_WORDS[word]
        elif word == "couple":
            section += 2
        elif word == "hundred":
            section = max(section, 1) * 100
        elif word in {"dozen", "dozens"}:
            section = max(section, 1) * 12
        elif word in {"decade", "decades"}:
            section = max(section, 1) * 10
        elif word in {"century", "centuries"}:
            section = max(section, 1) * 100
        elif word in _EN_MAGNITUDE:
            scale = _EN_MAGNITUDE[word]
            total += max(section, 1) * scale
            section = 0
    return float(total + section)


def body_number_mentions(text: str) -> list[tuple[float, float, str]]:
    """Arabic digits and qualifying Chinese numeric claims in note prose."""
    mentions: list[tuple[float, float, str]] = []
    occupied: list[tuple[int, int]] = []
    fuzzy_ranges = {
        "\u51e0\u5341\u4e07": (100_000, 999_999),
        "\u51e0\u767e\u4e07": (1_000_000, 9_999_999),
        "\u51e0\u5343\u4e07": (10_000_000, 99_999_999),
        "\u51e0\u4ebf": (100_000_000, 999_999_999),
        "\u51e0\u5341": (10, 99), "\u51e0\u767e": (100, 999),
        "\u51e0\u5343": (1_000, 9_999), "\u51e0\u4e07": (10_000, 99_999),
    }
    for match in _ZH_FUZZY.finditer(text):
        low, high = fuzzy_ranges[match.group().translate(_ZH_FUZZY_NORMALIZE)]
        mentions.append((low, high, match.group()))
        occupied.append(match.span())
    for match in _EN_SOURCE_NUMBER.finditer(text):
        if any(start < match.end() and end > match.start() for start, end in occupied):
            continue
        value = _arabic_number_value(match.group())
        mentions.append((value, value, match.group()))
        occupied.append(match.span())
    for match in _ZH_NUMBER.finditer(text):
        token = match.group()
        if any(start < match.end() and end > match.start() for start, end in occupied):
            continue
        has_unit = any(char in "\u5341\u767e\u5343\u4e07\u842c\u4ebf\u5104" for char in token)
        value = _chinese_integer(token)
        if value < 10 and not has_unit:
            continue
        mentions.append((float(value), float(value), token))
        occupied.append(match.span())
    return mentions


def _arabic_number_value(raw: str) -> float:
    parsed = re.match(r"(\d+(?:\.\d+)?)(?:[ \t-]+([a-z]+))?", raw.replace(",", ""), re.IGNORECASE)
    assert parsed is not None
    value = float(parsed.group(1))
    scale = (parsed.group(2) or "").casefold()
    return value * {
        "hundred": 100, **_EN_MAGNITUDE, "dozen": 12, "dozens": 12,
        "decade": 10, "decades": 10, "century": 100, "centuries": 100,
    }.get(scale, 1)


def source_number_mentions(text: str) -> list[tuple[float, float, str]]:
    """Arabic digits and English number phrases found in a transcript or quote."""
    mentions: list[tuple[float, float, str]] = []
    occupied: list[tuple[int, int]] = []
    for match in _EN_SOURCE_NUMBER.finditer(text):
        if any(start < match.end() and end > match.start() for start, end in occupied):
            continue
        value = _arabic_number_value(match.group())
        mentions.append((value, value, match.group()))
        occupied.append(match.span())
    for match in _EN_NUMBER.finditer(text):
        if any(start < match.end() and end > match.start() for start, end in occupied):
            continue
        value = _english_integer(match.group())
        mentions.append((value, value, match.group().strip()))
        occupied.append(match.span())
    return mentions


def number_is_supported(
    mention: tuple[float, float, str], source: str
) -> bool:
    low, high, _label = mention
    return any(
        source_low <= high and source_high >= low
        for source_low, source_high, _ in source_number_mentions(source)
    )


def match_fence_open(raw: str) -> tuple[str, int, str] | None:
    """CommonMark fence opener (0-3 spaces; backtick info string forbids backticks)."""
    m = _FENCE_OPEN.match(raw)
    if m is None:
        return None
    marker = m[1]
    rest = raw[m.end():]
    if marker[0] == "`" and "`" in rest:
        return None
    return marker[0], len(marker), rest


def is_fence_close(raw: str, ch: str, min_len: int) -> bool:
    m = _FENCE_OPEN.match(raw)
    return bool(m and m[1][0] == ch and len(m[1]) >= min_len and raw[m.end():].strip(" \t\r") == "")


def _term_pattern(term: str) -> str:
    pattern = r"\s+".join(map(re.escape, term.split()))
    if re.match(r"[A-Za-z0-9]", term):
        pattern = r"(?<![A-Za-z0-9])" + pattern
    if re.search(r"[A-Za-z0-9]$", term):
        pattern += r"(?![A-Za-z0-9])"
    return pattern


def term_occurs(term: str, source: str) -> bool:
    if not re.search(r"[A-Za-z0-9]", term):
        return _fold(term) in _fold(source)
    return bool(re.search(_term_pattern(term), source, re.IGNORECASE))


def caption_correction_pair(line: str) -> tuple[str, str] | None:
    correction = _CAPTION_CORRECTION.fullmatch(line)
    if correction is None:
        return None
    original = correction[1].strip().strip(_CORRECTION_QUOTES).strip()
    target = _CORRECTION_TARGET.match(correction[2].strip())
    corrected = target[0].strip().strip(_CORRECTION_QUOTES).strip() if target else ""
    return (original, corrected) if original and corrected else None


def _scan_balanced(
    text: str,
    start: int,
    open_ch: str,
    close_ch: str,
    skip_spans: list[tuple[int, int]] = (),
) -> int | None:
    depth = 0
    pos = start
    length = len(text)
    while pos < length:
        if pos > start:
            jumped = False
            for span_start, span_end in skip_spans:
                if span_start <= pos < span_end:
                    pos = span_end
                    jumped = True
                    break
            if jumped:
                continue
        ch = text[pos]
        if ch == "\n":
            return None
        if ch == "\\":
            pos += 2
            continue
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return pos + 1
        pos += 1
    return None


def _overlaps_forbidden_inline_span(text: str, start: int, end: int) -> bool:
    code_spans = [(match.start(), match.end()) for match in _INLINE_CODE.finditer(text)]
    for span_start, span_end in code_spans:
        if start < span_end and end > span_start:
            return True
    pos = 0
    length = len(text)
    while pos < length:
        jumped = False
        for span_start, span_end in code_spans:
            if span_start <= pos < span_end:
                pos = span_end
                jumped = True
                break
        if jumped:
            continue
        if text[pos] == "[":
            label_end = _scan_balanced(text, pos, "[", "]", code_spans)
            if label_end is not None and label_end < length and text[label_end] == "(":
                dest_end = _scan_balanced(text, label_end, "(", ")")
                if dest_end is not None:
                    if start < dest_end and end > pos:
                        return True
                    pos = dest_end
                    continue
        pos += 1
    return False


def _validate_doubt_anchor(anchor: str, explanation: str, preceding_raw: str | None) -> str | None:
    if not anchor or not explanation:
        return "原文出入 存疑行缺少锚点或说明"
    if "）" in explanation or "\n" in explanation:
        return "原文出入 存疑说明不得包含右括号或换行"
    if len(explanation) > MAX_DOUBT_CHARS:
        return f"原文出入 存疑说明超过 {MAX_DOUBT_CHARS} 字上限（当前 {len(explanation)} 字）"
    if preceding_raw is None:
        return (f"原文出入 存疑锚点 {anchor!r} 必须紧跟非 callout 段落或列表项。"
                "请将含存疑的 原文出入 放在说明段落与代码块之间")
    if preceding_raw.count(anchor) != 1:
        return f"原文出入 存疑锚点 {anchor!r} 须在前一段原文中恰好出现一次且不得跨 ⏱"
    cleaned = prose_without_times(preceding_raw)
    if cleaned.count(anchor) != 1:
        return f"原文出入 存疑锚点 {anchor!r} 在去时间码前段中须恰好出现一次"
    start = cleaned.index(anchor)
    end = start + len(anchor)
    if _overlaps_forbidden_inline_span(cleaned, start, end):
        return f"原文出入 存疑锚点 {anchor!r} 不得落入行内代码或链接"
    return None


def _name_transcription_issue(name: str, preceding: str | None) -> str | None:
    if not (1 <= len(name.split()) <= 4):
        return f"原文出入 人名转写限一至四个词: {name!r}"
    if preceding and any(
        not _overlaps_forbidden_inline_span(preceding, match.start(), match.end())
        for match in re.finditer(
            rf"(?<![A-Za-z0-9_\u00C0-\u024F'-]){re.escape(name)}(?![A-Za-z0-9_\u00C0-\u024F'-])",
            preceding,
        )
    ):
        return None
    return f"原文出入 人名转写须逐字出现在前一段的代码和链接之外: {name!r}"


def proper_names(text: str) -> list[str]:
    """Find capitalized Latin names, marked titles and explicitly named entities."""
    names = [match[1].strip() for match in _BOOK.finditer(text)]
    names.extend(match[1].strip() for match in _NAMED_ZH_TERM.finditer(text))
    for match in _LATIN_WORD.finditer(text):
        word = match[0]
        if len(word) < 2 or not word[0].isupper() or word.casefold() in _PROPER_SKIP:
            continue
        if word[1:].islower() and _is_sentence_start(text, match.start()):
            continue
        names.append(word)
    return names


def number_mentions(text: str) -> list[tuple[float, float, str]]:
    mentions: list[tuple[float, float, str]] = []

    def plus_scale(match: re.Match[str]) -> str:
        value = _arabic_number_value(f"{match['number']} {match['scale']}")
        mentions.append((value, value, match[0]))
        # The full phrase supplies the count, not either component on its own.
        return " "

    def decimal(match: re.Match[str]) -> str:
        whole = source_number_mentions(match[1])[0][0]
        fraction = "".join(str(_SPOKEN_DIGITS.index(word)) for word in match[2].lower().split())
        value = float(f"{int(whole)}.{fraction}")
        mentions.append((value, value, match[0]))
        return " "

    def mixed_decimal(match: re.Match[str]) -> str:
        value = float(f"{_EN_NUMBER_WORDS[match[1].casefold()]}.{match[2]}")
        mentions.append((value, value, match[0]))
        return " "

    def half(match: re.Match[str]) -> str:
        whole = _english_integer(match[1])
        words = match[1].casefold().split()
        # ASR can preserve the two alternatives as "seven seven and a half".
        if len(words) > 1 and words[-2] == words[-1]:
            mentions.append((whole, whole, words[-1]))
        mentions.append((whole + 0.5, whole + 0.5, match[0]))
        return " "

    text = _EN_PLUS_SCALE.sub(plus_scale, text)
    text = _MIXED_DECIMAL.sub(mixed_decimal, text)
    text = _SPOKEN_HALF.sub(half, text)
    text = _SPOKEN_DECIMAL.sub(decimal, text)
    return mentions + body_number_mentions(text) + source_number_mentions(text)


def split_months(text: str) -> tuple[str, dict[int, str]]:
    """Treat calendar months as months, so they cannot stand in for quantities."""
    months: dict[int, str] = {}

    def extract(match: re.Match[str]) -> str:
        label = match["zh"]
        if label is not None:
            month = int(label) if label.isascii() else _chinese_integer(label)
        else:
            label = match["en"]
            key = label.casefold()
            before = text[:match.start()]
            has_day = bool(_DAY_BEFORE_MONTH.search(before) or _MONTH_DATE_AFTER.match(text, match.end()))
            if not has_day and _CAPITALIZED_FOLLOWING_WORD.match(text, match.end()):
                return label
            date_context = has_day or (
                key != "mar" and (key != "may" or not label.islower())
                and bool(_MONTH_DATE_BEFORE.search(before))
            )
            # "may" is usually a modal verb; short "mar" can also be a verb.
            if not date_context and (
                label.islower() or (key in {"mar", "may"} and not label.isupper())
            ):
                return label
            month = _EN_MONTHS[key]
        months[month] = label
        return " " * len(match[0])

    return _MONTH.sub(extract, text), months


def _is_sentence_start(text: str, index: int) -> bool:
    previous = text[:index]
    return not re.search(r"[A-Za-z0-9\u4e00-\u9fff]", previous) or bool(
        re.search(r"[.!?。！？]\s*$", previous)
    )


def _tokens(text: str) -> list[str]:
    latin = [
        word.casefold()
        for word in _LATIN_WORD.findall(text)
        if len(word) >= 3 and word.casefold() not in _EN_STOP
    ]
    cjk: list[str] = []
    for run in _CJK_RUN.findall(text):
        # Non-overlapping pairs, so a short action can still share a third of its words.
        cjk.extend(run[index : index + 2] for index in range(0, len(run) - 1, 2))
    return latin + cjk


def _content_tokens(text: str) -> set[str]:
    """Latin words of length >= 4, plus every consecutive CJK pair."""
    latin = {
        word.casefold()
        for word in _LATIN_WORD.findall(text)
        if len(word) >= 4 and word.casefold() not in _EN_STOP
    }
    pairs: set[str] = set()
    for run in _CJK_RUN.findall(text):
        pairs.update(run[index : index + 2] for index in range(len(run) - 1))
    return latin | pairs


def _script_counts(text: str) -> tuple[int, int]:
    cjk = sum(len(run) for run in _CJK_RUN.findall(text))
    latin = len(_LATIN_WORD.findall(text))
    return cjk, latin


def _cross_script(prose: str, quote: str) -> bool:
    """True when the prose and the quote are not the same majority script."""
    # An untranslated proper name does not change the language of a sentence.
    for name in proper_names(prose):
        prose = prose.replace(name, " ")
    for name in proper_names(quote):
        quote = quote.replace(name, " ")
    prose_cjk, prose_latin = _script_counts(prose)
    quote_cjk, quote_latin = _script_counts(quote)
    prose_zh = prose_cjk > prose_latin and prose_cjk > 0
    quote_zh = quote_cjk > quote_latin and quote_cjk > 0
    prose_en = prose_latin > prose_cjk and prose_latin > 0
    quote_en = quote_latin > quote_cjk and quote_latin > 0
    return (prose_zh and quote_en) or (prose_en and quote_zh)


def clock_seconds(clock: str) -> int | None:
    parts = clock.split(":")
    if not 2 <= len(parts) <= 3 or not all(part.isascii() and part.isdigit() for part in parts):
        return None
    if len(parts[-1]) != 2 or int(parts[-1]) >= 60 or len(parts[-2]) < 2:
        return None
    if len(parts) == 3 and (len(parts[1]) != 2 or int(parts[1]) >= 60):
        return None
    return sum(int(part) * 60**index for index, part in enumerate(reversed(parts)))


def delivery_times(prose: str) -> set[int]:
    return {seconds for clock in _DELIVERY_TIME.findall(prose)
            if (seconds := clock_seconds(clock)) is not None}


def prose_without_times(prose: str) -> str:
    return _DELIVERY_TIME.sub(
        lambda match: "" if clock_seconds(match[1]) is not None else match[0], prose,
    ).strip()


def _extract_code_identifiers(text: str) -> list[str]:
    chunks: list[str] = []
    for match in _FENCED_CODE.finditer(text):
        body = match[0]
        first_nl = body.find("\n")
        if first_nl >= 0:
            body = body[first_nl + 1:]
        body = re.sub(r"(?:`{3,}|~{3,})\s*$", "", body)
        chunks.append(body)
    no_fence = _FENCED_CODE.sub(" ", text)
    for match in _INLINE_CODE.finditer(no_fence):
        chunks.append(match[0].strip("`"))
    found: list[str] = []
    seen: set[str] = set()
    for chunk in chunks:
        for match in _CODE_IDENT.finditer(chunk):
            ident, has_paren = match[1], bool(match[2])
            if ident.casefold() in _CODE_KEYWORDS or len(ident) < 3:
                continue
            if not ("." in ident or "_" in ident or any(ch.isupper() for ch in ident) or has_paren):
                continue
            if ident.startswith("_") and ident.endswith("_"):
                continue
            key = ident.casefold()
            if key not in seen:
                seen.add(key)
                found.append(ident)
    return found


def _strip_markdown_links(text: str) -> str:
    """Keep the visible label of each link or image."""
    angle_destination = re.compile(r"<(?:\\[^\r\n]|[^\\>\r\n])*>")
    title = re.compile(r'''"(?:\\[\s\S]|[^"\\])*"|'(?:\\[\s\S]|[^'\\])*'|\((?:\\[\s\S]|[^()\\])*\)''')
    whitespace = re.compile(r"\s*")
    label_ends: dict[int, int] = {}
    openings: list[int] = []
    for token in re.finditer(r"\\[\s\S]|[\[\]]", text):
        if token[0] == "[":
            openings.append(token.start())
        elif token[0] == "]" and openings:
            label_ends[openings.pop()] = token.start()

    link_token = re.compile(r"\\[\s\S]|!?\[")
    parts: list[str] = []
    pending = [(0, len(text))]
    while pending:
        start, stop = pending.pop()
        for match in link_token.finditer(text, start, stop):
            if match[0].startswith("\\"):
                continue
            label_end = label_ends.get(match.end() - 1)
            if label_end is None or label_end + 1 >= stop or text[label_end + 1] != "(":
                continue
            end = whitespace.match(text, label_end + 2, stop).end()
            if end < stop and text[end] == "<":
                destination = angle_destination.match(text, end, stop)
                if destination is None:
                    continue
                end = destination.end()
            else:
                depth = 0
                while end < stop and not text[end].isspace():
                    char = text[end]
                    if char == "\\":
                        end += 2
                        continue
                    if char == "(":
                        depth += 1
                    elif char == ")":
                        if depth == 0:
                            break
                        depth -= 1
                    end += 1
                if depth or end > stop:
                    continue
            after_space = whitespace.match(text, end, stop).end()
            if after_space > end:
                quoted_title = title.match(text, after_space, stop)
                if quoted_title:
                    after_space = whitespace.match(text, quoted_title.end(), stop).end()
            if after_space < stop and text[after_space] == ")":
                parts.append(text[start : match.start()])
                pending.append((after_space + 1, stop))
                pending.append((match.end(), label_end))
                break
        else:
            parts.append(text[start:stop])
    return "".join(parts)
