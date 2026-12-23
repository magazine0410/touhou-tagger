"""Offline Mandarin titlesort keys. Run with quoted titles to preview.

detect_language() is deliberately conservative. to_pinyin() takes text
already identified as Mandarin, including human-confirmed ambiguous titles.
No dictionaries are loaded just to import this module.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from importlib.util import find_spec
import re
import tempfile
import unicodedata

_HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
                  r"\U00020000-\U0002fa1f\U00030000-\U0003347f]+")
_KANA = re.compile(r"[ぁ-ゖゝゞァ-ヺヽヾㇰ-ㇿ々〻]")
_OTHER = re.compile(r"[\u1100-\u11ff\u3100-\u312f\u3130-\u318f가-힣]")
# These expressions count both for Mandarin detection and for protecting
# mixed titles from Japanese conversion. 開場 is also ordinary Japanese.
_SHARED_MARKERS = (
    r"你好|欢迎|歡迎|我们|我們|你们|你們|什么|甚麼|怎么|怎麼|这里|這裡|"
    r"的故事|主题曲|交响管乐|交響管樂"
)
# A credit or simplified opening label can justify skipping Japanese
# without being sufficient on its own to assign a Mandarin reading.
_JAPANESE_EXCLUSIONS = re.compile(_SHARED_MARKERS + r"|翻自|开场")
# Additional wording helps identify Mandarin in titles without kana.
# Avoid isolated shared characters such as 的 (also a Japanese suffix).
_CHINESE = re.compile(
    _SHARED_MARKERS
    + r"|您好|他们|他們|她们|她們|什麼|这个|這個|為什麼|为什么|"
    r"我爱你|我愛你|(?<![自無忘])我的|你的|你是|给你|給你|亲爱|親愛的|"
    r"天气|云海|中国风|中國風|普通话|普通話|"
    r"的(?:回忆|梦想|夜晚)|(?:风|風|雨|梦|夢|心)中的|重庆"
)
_CHINESE_VERSION = re.compile(r"\bChinese\s+ver(?:sion)?\b|中文版", re.I)
_JAPANESE_VERSION = re.compile(r"\b(?:JP|JPN|Japanese)\s*ver(?:sion)?\b|日本語版", re.I)

# Keep language detection available to the Japanese pass even when a hand
# edit breaks the table. Never replace reviewed readings with fallback guesses.
DATA_LOAD_ERROR: str | None = None
try:
    from chinese_romanizer_data import _PHRASES
    if not isinstance(_PHRASES, dict) or not _PHRASES:
        raise ValueError("_PHRASES must be a non-empty dictionary")
    for _key, _value in _PHRASES.items():
        if not (isinstance(_key, str) and _HAN.fullmatch(_key)
                and isinstance(_value, str) and _value.strip()):
            raise ValueError(f"Invalid phrase entry for {_key!r}")
except Exception as exc:
    DATA_LOAD_ERROR = f"Cannot load chinese_romanizer_data.py ({type(exc).__name__}: {exc})"
    _PHRASES = {}


def is_ready() -> bool:
    return DATA_LOAD_ERROR is None and all(
        find_spec(name) is not None for name in ("opencc", "jieba", "pypinyin")
    )


def get_install_hint() -> str:
    if DATA_LOAD_ERROR:
        return DATA_LOAD_ERROR
    return "For Mandarin Pinyin, install requirements/chinese.txt in the tagger environment."


@lru_cache(maxsize=2)
def _converter(direction: str):
    from opencc import OpenCC
    return OpenCC(direction)


@lru_cache(maxsize=4096)
def _simplified(ch: str) -> bool:
    # Being outside Japanese CP932 alone would also catch rare Japanese
    # characters. Require a distinct traditional counterpart as well.
    return (not ch.encode("cp932", "ignore") and find_spec("opencc") is not None
            and _converter("s2t").convert(ch) != ch)


def has_chinese_exclusion_marker(text: str) -> bool:
    """Check normalized text after the caller has masked reviewed Japanese titles."""
    return _JAPANESE_EXCLUSIONS.search(text) is not None


def detect_language(title: str, *, excluded_from_japanese: bool = False) -> str:
    """Return zh, ja, mixed or unknown. A Japanese exclusion alone proves nothing."""
    text = unicodedata.normalize("NFKC", title)
    if _OTHER.search(text) or "\ufffd" in text or any(
            unicodedata.category(c) == "Co" for c in text):
        return "unknown"
    if _KANA.search(text):
        return "mixed" if _CHINESE.search(text) else "ja"
    if _JAPANESE_VERSION.search(text):
        return "unknown"
    han = "".join(_HAN.findall(text))
    if len(han) < 2:
        return "unknown"
    if _CHINESE.search(text):
        return "zh"
    evidence = {c for c in han if _simplified(c)}
    # A version label may only describe the vocals (恋空飛行 Chinese ver.).
    supported = excluded_from_japanese or "的" in han or _CHINESE_VERSION.search(text)
    if len(evidence) >= 2 or (evidence and supported):
        return "zh"
    return "unknown"


@lru_cache(maxsize=1)
def _phrases() -> dict[str, str]:
    # Keyed like the analysis copy, so a traditional-spelled key still matches.
    return {_converter("t2s").convert(key): value for key, value in _PHRASES.items()}


@lru_cache(maxsize=1)
def _tokenizer():
    import jieba
    tokenizer = jieba.Tokenizer()
    # Do not share a writable dictionary cache between different users.
    with tempfile.TemporaryDirectory() as directory:
        tokenizer.tmp_dir = directory
        tokenizer.initialize()
    for phrase in _phrases():
        tokenizer.add_word(phrase)
    return tokenizer


def _word(syllables: list[str]) -> str:
    # Keep ü and disambiguate Xi'an from Xian without tone marks.
    return "".join(("'" if i and s[0] in "aeo" else "") + s
                   for i, s in enumerate(syllables)).capitalize()


def _pinyin_run(run: str, *, automatic: bool) -> str:
    from pypinyin import lazy_pinyin
    # Simplify the analysis copy so 重慶 and 銀行 receive phrase readings.
    text = _converter("t2s").convert(run)
    words = _tokenizer().lcut(text, HMM=False)
    if automatic and len(text) >= 6 and len(words) == len(text):
        # A long run without even one dictionary word can be garbled
        # metadata. Individual characters would still yield plausible Pinyin.
        raise ValueError(f"No word boundaries confirmed in {run!r}")
    phrases = _phrases()
    result = []
    for i, word in enumerate(words):
        # Jieba can split 每个月都 as 每个 | 月都. Here 都 means "all"
        # (dōu), whereas 月都 on its own names the Lunar Capital (dū).
        if word == "月都" and i:
            previous = words[i - 1]
            # 上 and 下 can also end a verb such as 飞上 before the place name.
            if (previous.endswith("个") or previous in {"月", "每", "本"}
                    or (i == 1 and previous in {"上", "下"} and i + 1 < len(words))):
                result.extend(("Yue", "Dou"))
                continue
        if word in phrases:
            result.append(phrases[word])
            continue
        # Keep calendar units separate from the day number (十九日).
        parts = re.fullmatch(r"([一二三四五六七八九十]+)(日)", word)
        for part in parts.groups() if parts else (word,):
            syllables = lazy_pinyin(part, v_to_u=True)
            if len(syllables) != len(part) or any(
                    not re.fullmatch("[a-züê]+", s) for s in syllables):
                raise ValueError(f"No complete Mandarin reading for {part!r}")
            result.append(_word(syllables))
    return " ".join(result)


def to_pinyin(title: str, *, automatic: bool = False) -> str:
    """Convert confirmed Mandarin text, preserving Latin credits and punctuation.

    Raise ValueError on an incomplete reading rather than silently dropping
    a character or writing a partial sort key.
    """
    normalized = unicodedata.normalize("NFKC", title)
    if _KANA.search(normalized) or _OTHER.search(normalized):
        raise ValueError("Mixed scripts require manual review")
    if not _HAN.search(title):
        return title
    if not is_ready():
        raise RuntimeError(get_install_hint())

    def render(match: re.Match[str]) -> str:
        start, end = match.span()
        prefix = " " if start and title[start - 1].isalnum() else ""
        suffix = " " if end < len(title) and title[end].isalnum() else ""
        return prefix + _pinyin_run(match.group(), automatic=automatic) + suffix

    return _HAN.sub(render, title)


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview Mandarin Pinyin without editing files.")
    parser.add_argument("titles", nargs="+", help="Quoted song titles")
    parser.add_argument("--assume-chinese", action="store_true",
                        help="Treat ambiguous Han titles as confirmed Mandarin")
    args = parser.parse_args()
    if not is_ready():
        parser.error(get_install_hint())
    for title in args.titles:
        language = detect_language(title)
        if language != "zh" and not args.assume_chinese:
            print(f"[{language}] {title} (skipped)")
            continue
        try:
            print(f"{title} -> {to_pinyin(title, automatic=not args.assume_chinese)}")
        except ValueError as exc:
            print(f"[review] {title} ({exc})")


if __name__ == "__main__":
    main()
