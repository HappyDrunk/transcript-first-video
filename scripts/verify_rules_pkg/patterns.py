"""Shared verification constants and compiled patterns."""

from __future__ import annotations

import re

import knowledge_note


QUOTE_WINDOW = knowledge_note.QUOTE_WINDOW
_STAMP = re.compile(r"^\[((?:[0-9]+:)?[0-9]{2,}:[0-5][0-9])\]([ \t]*)")
_ZH_NUMERAL = "零〇一二两兩三四五六七八九十百千万萬亿億"
_ZH_NUMBER = re.compile(rf"[{_ZH_NUMERAL}]+")
_ZH_FUZZY = re.compile(
    r"[几幾]十[万萬]|[几幾]百[万萬]|[几幾]千[万萬]|[几幾][亿億]|[几幾]十|[几幾]百|[几幾]千|[几幾][万萬]"
)
_ZH_FUZZY_NORMALIZE = str.maketrans("幾萬億", "几万亿")
_LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
_CJK_RUN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
_BOOK = re.compile(r"《([^》]{1,40})》")
_QUOTED_TERM = re.compile(r"[“\"]([^”\"]{2,40})[”\"]|「([^」]{2,40})」")
_PARENTHESIZED_ORIGINAL = re.compile(
    r"(?<=[\u3400-\u4dbf\u4e00-\u9fff”」])(?:[ \t]*（([^（）\n]+)）|[ \t]*\(([^()\n]+)\))"
)
_SENTENCE_SPLIT = re.compile(r"(?<!\d)\.|\.(?!\d)|[!?。！？]+")
_LAUNDER = re.compile(
    r"("
    r"asr[\s-]*(quality|fail)"
    r"|transcription fail"
    r"|transcript (failed|failure|is garbage|is unusable|is nonsense)"
    r"|quality[-\s]*gate failure"
    r"|speech recognition failed"
    r"|转写失败"
    r"|识别失败"
    r"|hallucinat"
    r")",
    re.IGNORECASE,
)
_FAILED_STATUS = {
    "failed",
    "not_finished",
    "quality_gate_failed",
    "no-extractable-content",
}
_EN_VERBS = {
    "ask", "call", "check", "copy", "count", "cut", "do", "don't", "drop",
    "export", "fill", "get", "keep", "leave", "list", "loosen", "mark",
    "move", "name", "open", "paste", "pick", "publish", "put", "raise",
    "read", "review", "send", "set", "skip", "slide", "snip", "start",
    "stop", "turn", "wait", "water", "write",
}
_EN_STOP = {
    "the", "and", "for", "that", "this", "with", "from", "your", "you", "are",
    "was", "not", "but", "its", "they", "them", "then", "than", "into", "about",
    "just", "what", "when", "where", "which", "who", "how", "can", "our",
    "their", "there", "here", "all", "have", "has", "had", "been", "being",
    "will", "would", "should", "could", "after", "before", "until", "only",
    "today", "again", "once", "over", "under", "into", "onto", "per",
}
_PROPER_SKIP = _EN_STOP | _EN_VERBS | {
    "a", "an", "or", "if", "so", "as", "at", "by", "in", "of", "on", "to",
    "is", "it", "we", "be", "do", "no", "yes", "new", "old", "out", "up",
}


_EN_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}


_EN_MAGNITUDE = {"thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12}
_EN_ABBREVIATED_MAGNITUDE = {"k": 10**3, "M": 10**6, "B": 10**9}
_ZH_MAGNITUDE = {
    "万": 10**4, "萬": 10**4, "亿": 10**8, "億": 10**8,
    "万亿": 10**12, "萬億": 10**12, "万億": 10**12, "萬亿": 10**12,
}
_ARABIC_MAGNITUDE = re.compile(
    r"(?<![A-Za-z0-9_.,])(?P<count>[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)"
    r"(?:[ \t]*(?P<zh>[万萬][亿億]|[万萬]|[亿億])(?![万萬亿億])|(?P<en>[kKMB])"
    r"(?:(?![A-Za-z0-9_])|(?=(?:GPUh|vCPUh)\b)))"
)
_ZH_APPROXIMATE_COUNT = re.compile(
    r"(?P<prefix>上|成|数|數|约|約|大约|大約)"
    r"(?P<scale>十[万萬]|十[亿億]|[万萬][亿億]|百[万萬]|千[万萬]|百|千|[万萬]|[亿億])"
    r"|(?<![总總参參函次点點指常变變倍分系度基位整小实實虚虛正负負奇偶质質合对對倒余餘模阶階导導级級人年天字词詞条條项項行列表页頁节節量值率比差和])"
    r"(?P<tens>[数數]十)(?![一二两兩三四五六七八九十零〇万萬亿億百千])"
)
_ZH_UNIT_SCALE_COUNT = re.compile(
    r"以(?P<scale>十[万萬]|十[亿億]|[万萬][亿億]|百[万萬]|千[万萬]|百|千|[万萬]|[亿億])"
    r"(?:美元|欧元|英镑|日元|元|块|人|次|个|台|座|栋|件|条|项|份)?[计計](?![算划策])"
)
_EN_APPROXIMATE_COUNT = re.compile(
    r"\b(?P<scale>hundreds|thousands|millions|billions)"
    r"(?:[ \t]+of[ \t]+(?P<of>thousands|millions|billions))?\b"
    r"|\b(?P<bare>dozens|decades|centuries)\b", re.IGNORECASE,
)
_EN_BARE_APPROXIMATE_RANGES = {"dozens": (12, 99), "decades": (10, 99), "centuries": (100, 999)}
_APPROXIMATE_SCALE = {"十": 10, "百": 100, "千": 1_000, "十万": 100_000, "十萬": 100_000,
                      "百万": 1_000_000, "百萬": 1_000_000, "千万": 10_000_000, "千萬": 10_000_000,
                      "十亿": 1_000_000_000, "十億": 1_000_000_000,
                      "hundred": 100, **_ZH_MAGNITUDE, **_EN_MAGNITUDE}
_INDEFINITE_PERCENT = re.compile(r"百分之[几幾](?![十百千万萬亿億])")
_ZH_IDIOM_QIANWAN = re.compile(
    rf"(?<![{_ZH_NUMERAL}几幾数數上成约約大到至])千[万萬]"
    r"(?=(?:不要|不能|不可|不得|不许|不許|别|別|莫|勿|要|记[得住]|記[得住]|小心|注意|留心|切[记記]))"
)
_NUMERAL_BASE = re.compile(
    rf"(?:(?<![{_ZH_NUMERAL}])(?:十六|[二八十])|(?<![A-Za-z0-9])(?<![0-9][.,])(?:16|10|8|2))[ \t]*[进進]制"
)
_MULTIPLIER_SUFFIX = re.compile(r"(?<=\d)[xX×](?![A-Za-z0-9_])")
_ACCELERATOR_HOUR = re.compile(r"(?<![A-Za-z0-9])(GPU|vCPU)h(?![A-Za-z0-9])", re.IGNORECASE)
_COMPOUND_NAME_BOUNDARY = re.compile(r"(?<=[a-z])(?=[A-Z])")
_INLINE_CODE = re.compile(r"(?<!`)(?P<ticks>`+)(?!`)[^\n]+?(?<!`)(?P=ticks)(?!`)")
_FENCED_CODE = re.compile(
    r"^ {0,3}(?P<fence>(?P<marker>`|~)(?P=marker){2,})(?!(?P=marker))"
    r"(?:(?<=`)[^`\n]*|(?<=~)[^\n]*)(?=\n|\Z)"
    r"(?:\n.*?(?:^ {0,3}(?P=fence)(?P=marker)*[ \t]*\r?$|\Z)|\Z)",
    re.MULTILINE | re.DOTALL,
)
_URL = re.compile(r"https?://[^\s`<>。！？、，；）]+", re.IGNORECASE)


_EN_SOURCE_NUMBER = re.compile(
    r"(?<![A-Za-z0-9])(?:\d+(?:,\d{3})*(?:\.\d+)?%?"
    r"(?:[ \t-]+(?:hundred|thousand|million|billion|trillion|dozens?|decades?|century|centuries))?%?)"
    r"(?![A-Za-z0-9]|[.,][0-9])",
    re.IGNORECASE,
)
_EN_PLUS_SCALE = re.compile(
    r"(?<![A-Za-z0-9])(?P<number>\d+(?:,\d{3})*(?:\.\d+)?)[ \t]+plus[ \t]+"
    r"(?P<scale>hundred|thousand|million|billion|trillion)\b",
    re.IGNORECASE,
)


_EN_NUMBER_WORD_PATTERN = (
    r"zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|"
    r"twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|"
    r"nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|"
    r"couple|hundred|thousand|million|billion|trillion|dozens?|decades?"
)
_EN_QUANTIFIED_COUNT_PREFIX = re.compile(
    rf"(?:\d|\b(?:{_EN_NUMBER_WORD_PATTERN}))[ \t-]+\Z", re.IGNORECASE,
)
# A scale may introduce the rest of one number. A plain "one and two"
# enumerates two values, so neither endpoint can be replaced with their sum.
_EN_SCALE_AND = r"(?:(?<=hundred)|(?<=thousand)|(?<=million)|(?<=billion)|(?<=trillion))[ -]+and[ -]+"
_EN_NUMBER = re.compile(
    rf"\b(?:{_EN_NUMBER_WORD_PATTERN})(?:(?:[ \t-]+|{_EN_SCALE_AND})(?:{_EN_NUMBER_WORD_PATTERN}))*"
    r"(?:[ \t-]+(?:century|centuries))?\b",
    re.IGNORECASE,
)


_EN_COUNT_RANGE = re.compile(
    rf"({_EN_NUMBER.pattern})[ \t]+(?:or|to)[ \t]+({_EN_NUMBER.pattern})",
    re.IGNORECASE,
)


_SPOKEN_DIGITS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_SPOKEN_DIGIT = "|".join(_SPOKEN_DIGITS)
_EN_OPEN_COUNT = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight)[ \t]+or[ \t]+(?:more|multiple)\b", re.IGNORECASE,
)
_SPOKEN_HALF = re.compile(rf"({_EN_NUMBER.pattern})[ \t]+and[ \t]+a[ \t]+half\b", re.IGNORECASE)
_MIXED_DECIMAL = re.compile(rf"(?<![A-Za-z0-9])({_SPOKEN_DIGIT})\.([0-9]+)(?![A-Za-z0-9])", re.IGNORECASE)
_SPOKEN_DECIMAL = re.compile(
    rf"({_EN_NUMBER.pattern})[ \t]+point[ \t]+"
    rf"((?:{_SPOKEN_DIGIT})(?:[ \t]+(?:{_SPOKEN_DIGIT}))*)\b",
    re.IGNORECASE,
)
_FRONTMATTER = re.compile(r"\A---\n.*?\n---[ \t]*(?:\n|\Z)", re.DOTALL)
_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$", re.MULTILINE)
_EMPTY_ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+#+)?[ \t]*$")
_SETEXT_UNDERLINE = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
_MARKDOWN_CODE_OR_COMMENT = re.compile(
    rf"{_FENCED_CODE.pattern}|{_INLINE_CODE.pattern}|(?P<comment><!--(?:.*?-->|.*))",
    _FENCED_CODE.flags,
)
_LIST_ITEM = re.compile(r"^\s*(?:[-+*][ \t]+(?:\d+[.)][ \t]+)?|\d+[.)][ \t]+)")
_INLINE_LIST_ITEM = re.compile(r"([：:；;])[ \t]*\d+[.)][ \t]+")
_DELIVERY_TIME = re.compile(r"⏱\ufe0f?[ \t]+((?:[0-9]+:)?[0-9]{2,}:[0-5][0-9])(?![\d:])")
_TIME_CLUSTER = re.compile(rf"(?:{_DELIVERY_TIME.pattern}(?:[ \t]*{_DELIVERY_TIME.pattern})*)")
_CALLOUT = re.compile(r"^>\s*\[!(note|tip|warning)\]\s*(.*)$")
_TERM_TITLE = re.compile(r"^术语\s*[:：]\s*(.*)$")
_TERM_ALIAS_SEPARATOR = re.compile(r"[/／()（）]")
_TERM_SHORT_GLOSS = re.compile(r"短释[：:]\s*(.*)")
_HYPHEN = re.compile(r"[-\u2010\u2011]")
_CAPTION_CORRECTION = re.compile(r"^(?:字幕|画面)写作\s*[:：]?\s*(.+?)[，,]\s*实为\s*[:：]?\s*(.+)$")
_CORRECTION_TARGET = re.compile(
    r'^(?:`[^`]+`|“[^”]+”|「[^」]+」|"[^"]+")|^.+?(?=[，,。；;！？（(]|\.(?:\s|$)|$)'
)
_CORRECTION_QUOTES = "`“”「」\""
DISCREPANCY_TITLE = "原文出入"
_DISCREPANCY_TYPE2 = re.compile(r"^口述代码[｜|]\s*([^｜|\n]+?)\s*[｜|]\s*([^\n]+)$")
_DISCREPANCY_TYPE3 = re.compile(r"^存疑[｜|]\s*「([^」\n]+)」\s*[｜|]\s*([^\n]+)$")
_DISCREPANCY_NAME = re.compile(
    r"人名转写[｜|]\s*「([A-Za-z\u00C0-\u024F](?:[A-Za-z\u00C0-\u024F .'-]*[A-Za-z\u00C0-\u024F])?)」"
)
_AI_CREDIT = re.compile(r"[（(](?:Claude|整理者|AI)[ \t]*补充(?:[，,][ \t]*非视频内容)?[）)]")
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_TABLE_SEP = re.compile(r"^[ \t]*\|?[\s:-]+\|[\s|:-]*$")
_MARKDOWN_LINK_SPAN = re.compile(r"\[[^\]\n]+\]\([^)\n]+\)")
_READER_FILLER = re.compile(r"若还记得|如果还记得|口播当时")
SCREEN_FALLBACK_NOTICE = "画面文字未能识别，本文仅据语音整理，未写到的画面内容不代表视频没有"
_SCREEN_ABSENCE = re.compile(
    r"(?:(?:视频|画面|屏幕|幻灯片|界面)(?:里|中|上|内)?|演示(?:里|中|上|内))(?:并|也|始终|全程|都|均|根本)?"
    r"(?:未曾|未|没有|没|无|不含|不包含)"
    r"(?:给出|出现|展示|显示|提供|包含|附上|附|贴出|放出|写出|列出|可见"
    r"|任何|完整(?!识别|读出|读取|提取|解析|辨认|展开)|可运行|可复制|代码|源码|命令)"
)
_DIRECT_QUOTE = re.compile(r'「[^」]*」|『[^』]*』|“[^”]*”|"[^"]*"')
_CODE_IDENT = re.compile(r"(?<![A-Za-z0-9_])([a-z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)*)(\s*\()?")
_CODE_KEYWORDS = {
    "def", "return", "import", "from", "for", "in", "if", "else", "elif", "while",
    "with", "as", "try", "except", "finally", "class", "pass", "break", "continue",
    "and", "or", "not", "is", "lambda", "yield", "async", "await", "raise", "assert",
    "del", "global", "nonlocal", "true", "false", "none", "null", "let", "const",
    "var", "function", "export", "default", "new", "typeof", "void", "self", "this",
    "cls", "args", "kwargs", "print", "len", "range", "open", "int", "str", "float",
    "bool", "list", "dict", "set", "tuple", "sum", "max", "min", "type", "super",
    "main", "init", "echo", "cd", "ls", "cat", "rm", "cp", "mv", "mkdir", "pwd",
    "python", "python3", "pip", "git", "bash", "sh", "node", "npm", "uv",
}
# Phase 6A calibrated thresholds (locked after offline dry-run distribution sweep).
MAX_CLUSTER_ANCHORS = 3          # P95 = 3 anchors/cluster (WARN when exceeded)
MAX_SLICE_CHARS = 220            # P90 = 214 chars/slice excluding code (WARN when exceeded)
MAX_TAIL_CHARS = 80              # Unlinked fact-free tail exemption cap
MAX_LEAD_CHARS = 120             # Unlinked fact-free lead-in paragraph exemption cap
MAX_TERM_SENTENCES = 2           # Hard FAIL cap per term block
MAX_TERM_CHARS = 120             # Hard FAIL cap per term block (P90 = 69, Max = 90)
TERM_COUNT_WARN_THRESHOLD = 12   # Soft WARN for glossary density (bidirectional review)
MAX_DOUBT_CHARS = 50             # Hard FAIL cap per 原文出入 Type-3 explanation
EDIT_DISTANCE_MAX_RATIO = 0.45
EDIT_DISTANCE_MAX_CHARS = 3
_NAMED_ZH_TERM = re.compile(
    r"(?:名为|名叫|公司|项目|品牌|机构)[ \t]*[“「]([^”」]+)[”」]"
)
_C04_START = ("先记住一句话", "这场在谈什么、谁")
ACTION_HEADING = knowledge_note.PLAIN_ACTION_HEADING
CONCISE_ACTION_HEADING = knowledge_note.CONCISE_ACTION_HEADING
_C04_END = ("可复用做法", "翻车或别用")
_C04_MIDDLE = {
    "讲座": ("主线论点",),
    "访谈": ("话题", "意见不一致的地方"),
    "大会": ("发布或主张了什么", "有证据的 / 只是说法"),
    "演示": ("演示了什么", "关键数字与条件"),
    "教程": ("操作步骤",),
}
_CONFERENCE_LEGACY = _C04_MIDDLE["大会"][-1]
_CONFERENCE_MAIN = "主线讲了什么"
_CONFERENCE_CLAIMS = "只是口头声称"


_MONTH_NAMES = "January February March April May June July August September October November December".split()
_EN_MONTHS = {
    spelling.casefold(): number
    for number, month in enumerate(_MONTH_NAMES, 1)
    for spelling in (month, month[:3])
}
_EN_MONTHS["sept"] = 9
_MONTH = re.compile(
    rf"(?<![\d{_ZH_NUMERAL}])(?P<zh>0?[1-9]|1[0-2]|[一二三四五六七八九]|十[一二]?)[ \t]*月"
    r"(?![内內]|以[内內]|时间|時間)"
    rf"|(?<![A-Za-z0-9])(?P<en>{'|'.join(sorted(_EN_MONTHS, key=len, reverse=True))})(?![A-Za-z0-9])",
    re.IGNORECASE,
)
_DAY_BEFORE_MONTH = re.compile(r"\b[0-9]{1,2}(?:st|nd|rd|th)?[ \t]+\Z", re.I)
_MONTH_DATE_BEFORE = re.compile(r"\b(?:in|of|during|since|until|by|from)[ \t]+\Z", re.I)
_MONTH_DATE_AFTER = re.compile(r"\.?[ \t]*[0-9]+\b")
_CAPITALIZED_FOLLOWING_WORD = re.compile(r"[ \t]+[A-Z][a-z]")


EVIDENCE_HEADING = "原文依据"
SCREEN_TAG = "[画面]"
UNCERTAIN_SCREEN_TAG = "[画面?]"
SCREEN_FILE = "screen.txt"
SCREEN_FRAMES = "screen-frames"
SLIDE_MARKER = re.compile(r"^\[幻灯片 ([1-9][0-9]*)\](?:[ \t]+frame-[0-9]+\.png)?$")
SLIDE_SELECTION = re.compile(r"^\[幻灯片 ([1-9][0-9]*)\](?:[ \t]+.+)?$")
OMISSION_LINE = re.compile(r"^本文略去[｜|]\s*(.*?)\s*$")
TIME_TOLERANCE = 15
MISSING_TIMESTAMPS = "缺时间戳，请用带时间戳的转写重跑"
_NO_DISAGREEMENT = re.compile(r"不适用[（(]文稿中未出现意见分歧[）)][。.]?")
_ENGLISH_WORD = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]+(?:['’‐‑-][A-Za-z]+)*(?![A-Za-z0-9])")


_ZH_VERSION = re.compile(rf"第[ \t]*([0-9]+|[{_ZH_NUMERAL}]+)[ \t]*版")
_V_VERSION = re.compile(r"(?<![A-Za-z0-9_])v([0-9]+)(?![A-Za-z0-9_]|\.[0-9])", re.IGNORECASE)
_DATE_INTEGER = rf"(?:[0-9]{{1,2}}|[{_ZH_NUMERAL}]+)"
_EN_MONTH_NAME = "|".join(sorted(_EN_MONTHS, key=len, reverse=True))
_CALENDAR_DATES = (
    re.compile(r"(?<![0-9])(?P<year>(?:19|20)[0-9]{2})-(?P<month>[0-9]{1,2})-(?P<day>[0-9]{1,2})(?![0-9])"),
    re.compile(
        rf"(?<![0-9{_ZH_NUMERAL}])(?:(?P<year>(?:19|20)[0-9]{{2}})[ \t]*年[ \t]*)?"
        rf"(?P<month>{_DATE_INTEGER})[ \t]*月[ \t]*(?P<day>{_DATE_INTEGER})[ \t]*[日号]"
    ),
    re.compile(
        rf"(?<![A-Za-z0-9])(?P<month>{_EN_MONTH_NAME})\.?[ \t]+"
        r"(?P<day>[0-9]{1,2})(?:st|nd|rd|th)?(?![0-9])"
        r"(?:,?[ \t]+(?P<year>(?:19|20)[0-9]{2})(?![0-9]))?", re.IGNORECASE,
    ),
    re.compile(
        rf"(?<![A-Za-z0-9])(?P<day>[0-9]{{1,2}})(?:st|nd|rd|th)?[ \t]+(?P<month>{_EN_MONTH_NAME})(?![A-Za-z])"
        r"(?:,?[ \t]+(?P<year>(?:19|20)[0-9]{2})(?![0-9]))?", re.IGNORECASE,
    ),
)
_OCR_DATE_SEPARATOR = re.compile(
    rf"(?<![A-Za-z0-9])((?:{_EN_MONTH_NAME})\.?[ \t]+[0-9]{{1,2}})\.(?=[ \t]+(?:19|20)[0-9]{{2}}"
    r"(?:[ \t]+[0-9]{1,2}:[0-5][0-9]\b|[ \t]*$))", re.IGNORECASE,
)
_MILLISECONDS_SUFFIX = re.compile(r"(?<=\d)[ \t]*ms(?![A-Za-z0-9_])", re.IGNORECASE)
_SPOKEN_YEAR = re.compile(
    r"(?<![A-Za-z0-9])(?:(?:early|mid|late|in)[ \t-]+)+(?P<year>(?:19|20)?[0-9]{2})(?![A-Za-z0-9]|\.[0-9])",
    re.IGNORECASE,
)
_ZH_YEAR = re.compile(
    rf"(?<![A-Za-z0-9$€£¥{_ZH_NUMERAL}])(?P<year>(?:19|20)[0-9]{{2}}|[二两兩][〇零一二三四五六七八九]{{3}})[ \t]*年"
)
_BARE_YEAR = re.compile(r"(?<![A-Za-z0-9_.,$€£¥+\-])(?:19|20)[0-9]{2}(?![A-Za-z0-9_%]|[.,][0-9])")
_QUANTITY_SUFFIX = re.compile(
    r"^[ \t]*(?:%|[个個家人项項次秒分天周月元块塊张張份本台件名位条條行篇倍种種万萬亿億多余餘]|美元|小时|小時"
    r"|(?:hours?|minutes?|seconds?|days?|weeks?|months?|years?|images?|recordings?|stores?|markets?"
    r"|models?|systems?|items?|users?|engineers?|employees?|people|boxes|tests?|requests?|countries|pieces?"
    r"|PRs?|repos?|repositor(?:y|ies)|lines?|files?|agents?|teams?"
    r"|tokens?|percent|dollars?|bytes?|[KMGT]B|hundred|thousand|million|billion|dozens?|decades?|plus)\b)",
    re.IGNORECASE,
)


_SCREEN_NARRATION = re.compile(
    r"画面上|(?<![\u4e00-\u9fff])图上|视频展示了|口播提到|(?:把)?镜头(?:拉远|拉近|推近|切到)|"
    r"(?:画面|幻灯片|屏幕(?:上)?)(?:把|写明|标明|显示|写着|列出|标出|补充|说明|"
    r"还给出|还说明|还列出|给出|标注|写成|画成|用)"
)
_UNIT = re.compile(r"(?<![A-Za-z_])(?:[KMG]i?B)(?![A-Za-z0-9_])")
_METRIC = re.compile(
    r"(?<![A-Za-z0-9_.])([0-9]+(?:[.,][0-9]+)?)[ \t]*"
    r"(KiB|MiB|GiB|KB|MB|GB|Hz|ms|B|M|K|%|s|万|亿)(?![A-Za-z0-9_])"
)
_ORDINAL = re.compile(r"第[三四五六七八九十3-9]个([\u4e00-\u9fff]{2,6})")
_VERSIONED_ENTITY = re.compile(
    r"(?<![A-Za-z0-9_-])([A-Za-z][A-Za-z0-9-]*?)[-_]?(\d+)[._](\d+)(?![A-Za-z0-9_])"
)
_ASR_CANDIDATE = re.compile(r"[A-Za-z][A-Za-z0-9._-]*")
_HAN = re.compile(r"[\u4e00-\u9fff]")
_CAPITALIZED_TITLE = re.compile(r"\b[A-Z][a-zA-Z0-9-]*(?:[ \t]+[A-Z][a-zA-Z0-9-]*)+\b")
_ENGLISH_PHRASE = re.compile(r"\b[a-z]{2,}(?:\s+[a-z]{2,}){2,}\b")
_ENGLISH_QUANTITY = re.compile(
    r"\b(?:\d+(?:\s*(?:to|-|or)\s*\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)"
    r"\s+(?:years?|months?|weeks?|days?|hours?|minutes?|seconds?|percent|million|billion|thousand|people|times)\b",
    re.IGNORECASE,
)


_PERCENTAGE = re.compile(r"(?<![\d.])([+\-\u2212]?\d+(?:\.\d+)?)\s*[%％]")
_PERCENT_RANGE = re.compile(r"\s*[–\-~～至到]\s*")
_SCREEN_ASSIGNMENT = re.compile(
    r"^[ \t]*(?:\[\d{2}:\d{2}(?::\d{2})?\]\[画面\??\]\s*)?([A-Za-z][A-Za-z0-9_]{0,15})\s*=",
    re.MULTILINE,
)
_IDENTIFIER = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_]*(?![A-Za-z0-9_])")
