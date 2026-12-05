#!/usr/bin/env python3
"""Deterministic verification of the reader's note and its transcript evidence.

When monkeypatching, target the defining submodule in verify_rules_pkg. If a
caller imports the symbol directly, patch the reference it uses.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import unicodedata
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from itertools import chain
from pathlib import Path

import knowledge_note
import quality_gate

from verify_rules_pkg.patterns import (
    QUOTE_WINDOW, _STAMP, _ZH_NUMERAL, _ZH_NUMBER, _ZH_FUZZY, _ZH_FUZZY_NORMALIZE,
    _LATIN_WORD, _CJK_RUN, _BOOK, _QUOTED_TERM, _PARENTHESIZED_ORIGINAL,
    _SENTENCE_SPLIT, _LAUNDER, _FAILED_STATUS, _EN_VERBS, _EN_STOP, _PROPER_SKIP,
    _EN_NUMBER_WORDS, _EN_MAGNITUDE, _EN_ABBREVIATED_MAGNITUDE, _ZH_MAGNITUDE,
    _ARABIC_MAGNITUDE, _ZH_APPROXIMATE_COUNT, _ZH_UNIT_SCALE_COUNT,
    _EN_APPROXIMATE_COUNT, _EN_BARE_APPROXIMATE_RANGES, _APPROXIMATE_SCALE,
    _INDEFINITE_PERCENT, _ZH_IDIOM_QIANWAN, _NUMERAL_BASE, _MULTIPLIER_SUFFIX,
    _ACCELERATOR_HOUR, _COMPOUND_NAME_BOUNDARY, _INLINE_CODE, _FENCED_CODE, _URL,
    _EN_SOURCE_NUMBER, _EN_PLUS_SCALE, _EN_NUMBER_WORD_PATTERN,
    _EN_QUANTIFIED_COUNT_PREFIX, _EN_SCALE_AND, _EN_NUMBER, _EN_COUNT_RANGE,
    _SPOKEN_DIGITS, _SPOKEN_DIGIT, _EN_OPEN_COUNT, _SPOKEN_HALF, _MIXED_DECIMAL,
    _SPOKEN_DECIMAL, _FRONTMATTER, _HEADING, _EMPTY_ATX_HEADING, _SETEXT_UNDERLINE,
    _MARKDOWN_CODE_OR_COMMENT, _LIST_ITEM, _INLINE_LIST_ITEM, _DELIVERY_TIME,
    _TIME_CLUSTER, _CALLOUT, _TERM_TITLE, _TERM_ALIAS_SEPARATOR, _TERM_SHORT_GLOSS,
    _HYPHEN, _CAPTION_CORRECTION, _CORRECTION_TARGET, _CORRECTION_QUOTES,
    DISCREPANCY_TITLE, _DISCREPANCY_TYPE2, _DISCREPANCY_TYPE3, _DISCREPANCY_NAME,
    _AI_CREDIT, _FENCE_OPEN, _TABLE_SEP, _MARKDOWN_LINK_SPAN, _READER_FILLER,
    SCREEN_FALLBACK_NOTICE, _SCREEN_ABSENCE, _DIRECT_QUOTE, _CODE_IDENT, _CODE_KEYWORDS,
    MAX_CLUSTER_ANCHORS, MAX_SLICE_CHARS, MAX_TAIL_CHARS, MAX_LEAD_CHARS,
    MAX_TERM_SENTENCES, MAX_TERM_CHARS, TERM_COUNT_WARN_THRESHOLD, MAX_DOUBT_CHARS,
    EDIT_DISTANCE_MAX_RATIO, EDIT_DISTANCE_MAX_CHARS, _NAMED_ZH_TERM, _C04_START,
    ACTION_HEADING, CONCISE_ACTION_HEADING, _C04_END, _C04_MIDDLE, _CONFERENCE_LEGACY,
    _CONFERENCE_MAIN, _CONFERENCE_CLAIMS, _MONTH_NAMES, _EN_MONTHS, _MONTH,
    _DAY_BEFORE_MONTH, _MONTH_DATE_BEFORE, _MONTH_DATE_AFTER,
    _CAPITALIZED_FOLLOWING_WORD, EVIDENCE_HEADING, SCREEN_TAG, UNCERTAIN_SCREEN_TAG,
    SCREEN_FILE, SCREEN_FRAMES, SLIDE_MARKER, SLIDE_SELECTION, OMISSION_LINE,
    TIME_TOLERANCE, MISSING_TIMESTAMPS, _NO_DISAGREEMENT, _ENGLISH_WORD, _ZH_VERSION,
    _V_VERSION, _DATE_INTEGER, _EN_MONTH_NAME, _CALENDAR_DATES, _OCR_DATE_SEPARATOR,
    _MILLISECONDS_SUFFIX, _SPOKEN_YEAR, _ZH_YEAR, _BARE_YEAR, _QUANTITY_SUFFIX,
    _SCREEN_NARRATION, _UNIT, _METRIC, _ORDINAL, _VERSIONED_ENTITY, _ASR_CANDIDATE,
    _HAN, _CAPITALIZED_TITLE, _ENGLISH_PHRASE, _ENGLISH_QUANTITY, _PERCENTAGE,
    _PERCENT_RANGE, _SCREEN_ASSIGNMENT, _IDENTIFIER,
)
from verify_rules_pkg.text import (
    _compact, _fold, _chinese_integer, _english_integer, body_number_mentions,
    _arabic_number_value, source_number_mentions, number_is_supported, match_fence_open,
    is_fence_close, _term_pattern, term_occurs, caption_correction_pair, _scan_balanced,
    _overlaps_forbidden_inline_span, _validate_doubt_anchor, _name_transcription_issue,
    proper_names, number_mentions, split_months, _is_sentence_start, _tokens,
    _content_tokens, _script_counts, _cross_script, clock_seconds, delivery_times,
    prose_without_times, _extract_code_identifiers, _strip_markdown_links,
)
from verify_rules_pkg.models import (
    DeliverySection, QuoteMatch, Quote, RuleContext, NumberRange, NumericValue,
)
from verify_rules_pkg.structure import (
    middle_headings, _is_table_block, delivery_parts, markdown_headings,
    delivery_sections, closing_heading, _is_ordered_subsequence, delivery_structure,
    delivery_evidence, caption_structure,
)
from verify_rules_pkg.corrections import (
    _levenshtein, _norm_ascii_digits, _numeric_signature, _expands_name_token,
    _normalized_correction, _secondary_asr_variant, _discrepancy_type1_laundering_issue,
    _term_sentences, _term_definition, spoken_code_entries, _spoken_tokens,
    _code_to_spoken_tokens, _spoken_code_readback_mismatch, caption_corrections,
    explanation_issues,
)
from verify_rules_pkg.canonical import (
    _integer_label, canonical_numbers,
)
from verify_rules_pkg.context import (
    parse_stamp, screen_mode, screen_tag, _screen_status, screen_unread, _screen_source,
    _screen_lines, screen_slide_groups, _screen_index, _fmt, _speech, _checked_clock,
    selection_endpoint, transcript_segments, TranscriptIndex, _verbatim_haystack,
    _end_quotes, _cites, build_context,
)
from verify_rules_pkg.rules_core import (
    r01_gate, r15_failed_status, _result, r04_quotes_verbatim, r05_timestamps,
    match_link, linked_quotes, _with_parents, _fixed_explanation, c04a_structure,
    _strip_code, _code_ident_grounded, _split_time_clusters, _has_new_verifiable_facts,
    c04b_trace, _remove_properties, _grounding_word, _grounded_term_occurs,
    action_sentences, r13_today_step,
)
from verify_rules_pkg.grounding import (
    _adjacent_screen_excerpts, c04c_grounding, c04d_explanations, _correction_sources,
    _body_prose, _version_groups, _version_conflicts,
)
from verify_rules_pkg.reader_warnings import (
    _reader_r2_warnings, _reader_warnings, warnings,
)
from verify_rules_pkg.registry import (
    RULES, run_rules, failure_lines,
)
