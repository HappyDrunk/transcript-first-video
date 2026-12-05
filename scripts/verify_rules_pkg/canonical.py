"""Canonical number extraction for evidence comparisons."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from .patterns import (
    _ZH_NUMBER, _EN_NUMBER_WORDS, _EN_ABBREVIATED_MAGNITUDE, _ZH_MAGNITUDE, _ARABIC_MAGNITUDE,
    _ZH_APPROXIMATE_COUNT, _ZH_UNIT_SCALE_COUNT, _EN_APPROXIMATE_COUNT,
    _EN_BARE_APPROXIMATE_RANGES, _APPROXIMATE_SCALE, _INDEFINITE_PERCENT, _ZH_IDIOM_QIANWAN,
    _NUMERAL_BASE, _MULTIPLIER_SUFFIX, _EN_QUANTIFIED_COUNT_PREFIX, _EN_COUNT_RANGE,
    _EN_OPEN_COUNT, _EN_MONTHS, _ZH_VERSION, _V_VERSION, _CALENDAR_DATES, _OCR_DATE_SEPARATOR,
    _MILLISECONDS_SUFFIX, _SPOKEN_YEAR, _ZH_YEAR, _BARE_YEAR, _QUANTITY_SUFFIX,
)
from .text import (
    _chinese_integer, _english_integer, number_mentions, split_months,
)
from .models import (
    NumberRange, NumericValue,
)


def _integer_label(label: str) -> int:
    return int(label) if label.isascii() else _chinese_integer(label)


def canonical_numbers(text: str, *, screen: bool = False) -> tuple[str, list[NumericValue]]:
    """Separate calendar values and versions before comparing ordinary quantities."""
    if screen:
        text = _OCR_DATE_SEPARATOR.sub(r"\1,", text)
    # Keep the whole decimal before the number lexer meets a Latin suffix.
    text = _MULTIPLIER_SUFFIX.sub(" ", _MILLISECONDS_SUFFIX.sub(" 毫秒", text))
    text = _INDEFINITE_PERCENT.sub(" ", text)
    text = _ZH_IDIOM_QIANWAN.sub(lambda match: " " * len(match[0]), text)
    text = _NUMERAL_BASE.sub(lambda match: " " * len(match[0]), text)
    values: list[NumericValue] = []

    def magnitude(match: re.Match[str]) -> str:
        if match["zh"]:
            scale = _ZH_MAGNITUDE[match["zh"]]
        else:
            abbreviation = "k" if match["en"] == "K" else match["en"]
            scale = _EN_ABBREVIATED_MAGNITUDE[abbreviation]
        value = float(Decimal(match["count"].replace(",", "")) * scale)
        values.append(NumericValue("number", NumberRange(value, value), match[0]))
        return " " * len(match[0])

    def approximate(match: re.Match[str]) -> str:
        if match.re is _EN_APPROXIMATE_COUNT and match["bare"]:
            if _EN_QUANTIFIED_COUNT_PREFIX.search(match.string, 0, match.start()):
                return match[0]
            low, high = _EN_BARE_APPROXIMATE_RANGES[match["bare"].casefold()]
            label = match[0]
        elif match.re is _ZH_UNIT_SCALE_COUNT:
            low = _APPROXIMATE_SCALE[match["scale"]]
            high = 10 * low - 1
            label = match["scale"]
        elif match.re is _ZH_APPROXIMATE_COUNT:
            if match["tens"]:
                low, high, label = 10, 99, match["tens"]
            else:
                low = _APPROXIMATE_SCALE[match["scale"]]
                high = 10 * low - 1
                label = match["scale"] if match["prefix"] == "上" else match[0]
        else:
            low = _APPROXIMATE_SCALE[match["scale"].casefold()[:-1]]
            if match["of"]:
                low *= _APPROXIMATE_SCALE[match["of"].casefold()[:-1]]
            high = 10 * low - 1
            label = match[0]
        values.append(NumericValue("approximate_count", NumberRange(low, high), label))
        return " " * len(match[0])

    text = _ARABIC_MAGNITUDE.sub(magnitude, text)
    text = _ZH_UNIT_SCALE_COUNT.sub(approximate, text)
    text = _ZH_APPROXIMATE_COUNT.sub(approximate, text)
    text = _EN_APPROXIMATE_COUNT.sub(approximate, text)

    def calendar_date(match: re.Match[str]) -> str:
        month_label, day_label = match["month"], match["day"]
        month = _EN_MONTHS.get(month_label.casefold())
        if month is None:
            month = _integer_label(month_label)
        day = _integer_label(day_label)
        year = int(match["year"]) if match["year"] else None
        try:
            date(year or 2000, month, day)
        except ValueError:
            return match[0]
        calendar = (year, month, day) if year is not None else (month, day)
        values.append(NumericValue("date", calendar, match[0]))
        values.append(NumericValue("month", month, month_label))
        if year is not None:
            values.append(NumericValue("year", year, match["year"]))
            values.append(NumericValue("date", (month, day), match[0]))
        return " " * len(match[0])

    for pattern in _CALENDAR_DATES:
        text = pattern.sub(calendar_date, text)

    def version(match: re.Match[str]) -> str:
        values.append(NumericValue("version", _integer_label(match[1]), match[1]))
        return " " * len(match[0])

    text = _V_VERSION.sub(version, _ZH_VERSION.sub(version, text))

    def year_value(match: re.Match[str]) -> str:
        if _QUANTITY_SUFFIX.match(text[match.end():]):
            return match[0]
        label = match["year"]
        year = _integer_label(label)
        if len(label) == 2:
            year += 2000
        values.append(NumericValue("year", year, label))
        return " " * len(match[0])

    text = _SPOKEN_YEAR.sub(year_value, text)
    text = _ZH_YEAR.sub(year_value, text)
    text, months = split_months(text)
    values.extend(NumericValue("month", month, label) for month, label in months.items())

    def bare_year(match: re.Match[str]) -> str:
        if _QUANTITY_SUFFIX.match(text[match.end():]) or re.search(r"[$€£¥][ \t]*$", text[:match.start()]):
            return match[0]
        values.append(NumericValue("bare_year", int(match[0]), match[0]))
        return " " * len(match[0])

    text = _BARE_YEAR.sub(bare_year, text)

    def count_range(low: float, high: float, label: str) -> str:
        if 1 <= low < high <= 9 and high == low + 1:
            values.append(NumericValue("count_range", NumberRange(low, high), label))
            return " " * len(label)
        return label

    def chinese_count_range(match: re.Match[str]) -> str:
        label = match[0]
        if len(label) != 2:
            return label
        return count_range(_chinese_integer(label[0]), _chinese_integer(label[1]), label)

    def english_count_range(match: re.Match[str]) -> str:
        if re.match(r"[ \t]+point\b", text[match.end():], re.IGNORECASE):
            return match[0]
        return count_range(_english_integer(match[1]), _english_integer(match[2]), match[0])

    def english_open_count(match: re.Match[str]) -> str:
        low = _EN_NUMBER_WORDS[match[1].casefold()]
        values.append(NumericValue("open_count", low, match[0]))
        values.append(NumericValue("number", NumberRange(low, low), match[1]))
        return " " * len(match[0])

    text = _ZH_NUMBER.sub(chinese_count_range, text)
    text = _EN_COUNT_RANGE.sub(english_count_range, text)
    text = _EN_OPEN_COUNT.sub(english_open_count, text)
    values.extend(NumericValue("number", NumberRange(low, high), label) for low, high, label in number_mentions(text))
    return text, values
