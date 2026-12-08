"""Script- and word-aware language detection.

The old version treated every text without Cyrillic as English.  That is wrong
for Hebrew, Arabic, Greek, CJK and many other languages.  This module combines
Unicode script statistics with Russian/English function-word signals and
returns one of: RU, EN, MULTI, OTHER, UNKNOWN.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Iterable

LANGUAGES = ("RU", "EN", "MULTI", "OTHER", "UNKNOWN")

_WORD_RE = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*", re.UNICODE)

# Links, handles and e-mail addresses are mostly Latin brand noise.  They
# should not turn a Russian channel into an English one.
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)
_TME_RE = re.compile(r"\b(?:t\.me|telegram\.me)/\S+", re.I)
_DOMAIN_RE = re.compile(
    r"\b(?:[a-z0-9][a-z0-9-]*\.)+(?:com|ru|net|org|io|me|tv|ai|app|link|co|site|shop|pro)\b(?:/\S*)?",
    re.I,
)
_MENTION_RE = re.compile(r"(?<![A-Za-z0-9_])@[A-Za-z][A-Za-z0-9_]{3,}")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def _clean_for_language(text: str) -> str:
    if not text:
        return ""
    text = _URL_RE.sub(" ", text)
    text = _TME_RE.sub(" ", text)
    text = _EMAIL_RE.sub(" ", text)
    text = _MENTION_RE.sub(" ", text)
    text = _DOMAIN_RE.sub(" ", text)
    return text

# Function words are a useful signal when a text contains many brand names in
# the other script (e.g. Russian sentences full of English AI product names).
RU_STOPWORDS = {
    "и", "в", "во", "не", "на", "что", "это", "для", "как", "с", "со", "по",
    "из", "у", "к", "о", "об", "а", "но", "или", "же", "то", "все", "мы",
    "вы", "они", "он", "она", "оно", "я", "ты", "бы", "был", "была", "было",
    "быть", "есть", "нет", "да", "при", "про", "без", "до", "от", "под",
    "над", "за", "через", "после", "перед", "между", "так", "там", "тут",
    "здесь", "когда", "где", "почему", "который", "которая", "которые",
    "его", "её", "их", "мой", "моя", "мои", "твой", "наш", "ваш", "свой",
    "этот", "эта", "эти", "тот", "та", "те", "очень", "можно", "нужно",
    "будет", "будут", "чтобы", "если", "чем", "только", "уже", "ещё", "еще",
    "всё", "все", "какой", "какая", "какие", "кто", "них", "него", "нее",
    "неё", "нас", "вас", "себя", "этом", "этого", "этой", "тому", "потом",
    "сейчас", "также", "более", "менее", "самый", "самая", "самые",
}

EN_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "than", "so", "to",
    "of", "in", "on", "at", "by", "for", "with", "without", "from", "into",
    "about", "as", "is", "are", "was", "were", "be", "been", "being", "am",
    "do", "does", "did", "have", "has", "had", "will", "would", "can", "could",
    "should", "may", "might", "must", "this", "that", "these", "those", "it",
    "its", "you", "your", "we", "our", "they", "their", "he", "she", "his",
    "her", "them", "i", "my", "me", "us", "not", "no", "yes", "all", "any",
    "some", "more", "most", "other", "such", "only", "own", "same", "too",
    "very", "just", "also", "how", "what", "when", "where", "why", "who",
    "which", "there", "here", "now", "up", "down", "out", "over", "under",
    "again", "once", "both", "each", "few", "many", "much", "one", "two",
}

# Cyrillic letters that are rare/absent in Russian but common in neighbouring
# languages.  They help avoid calling Ukrainian/Serbian/etc. texts Russian.
OTHER_CYRILLIC = set("іїєґўђјљњћџќѓѕ")

_HEBREW = "HEBREW"
_ARABIC = "ARABIC"
_GREEK = "GREEK"
_CJK_MARKERS = ("CJK", "HIRAGANA", "KATAKANA", "HANGUL", "BOPOMOFO")
_OTHER_SCRIPT_MARKERS = (
    "DEVANAGARI", "BENGALI", "GURMUKHI", "GUJARATI", "ORIYA", "TAMIL",
    "TELUGU", "KANNADA", "MALAYALAM", "SINHALA", "THAI", "LAO", "TIBETAN",
    "MYANMAR", "GEORGIAN", "ARMENIAN", "ETHIOPIC", "CHEROKEE", "MONGOLIAN",
)


@dataclass
class LanguageResult:
    code: str
    confidence: float
    details: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "code": self.code,
            "confidence": round(self.confidence, 3),
            **self.details,
        }


def _script_for_char(ch: str) -> str:
    name = unicodedata.name(ch, "")
    if not name:
        return "other"
    if "CYRILLIC" in name:
        return "cyrillic"
    if "LATIN" in name:
        return "latin"
    if _HEBREW in name:
        return "hebrew"
    if _ARABIC in name:
        return "arabic"
    if _GREEK in name:
        return "greek"
    if any(marker in name for marker in _CJK_MARKERS):
        return "cjk"
    if any(marker in name for marker in _OTHER_SCRIPT_MARKERS):
        return "other_script"
    return "other"


def _normalize_word(word: str) -> str:
    return word.casefold().replace("ё", "е")


def detect_language(
    title: str = "",
    about: str = "",
    posts: Iterable[str] | None = None,
) -> LanguageResult:
    """Detect the predominant language of a channel.

    Title, description and recent posts are weighted.  The result intentionally
    prefers ``UNKNOWN`` over a guess when there is almost no text.
    """
    posts = list(posts or [])
    weighted_texts: list[tuple[str, float]] = []
    if title:
        weighted_texts.append((title, 1.5))
    if about:
        weighted_texts.append((about, 3.0))
    for post in posts:
        if post:
            # Recent posts are the most representative part of a channel.
            weighted_texts.append((post, 1.5))

    if not weighted_texts:
        return LanguageResult("UNKNOWN", 0.0, {"reason": "no text available"})

    script_letters: dict[str, float] = defaultdict(float)
    words: dict[str, float] = defaultdict(float)
    total_letters = 0.0
    total_words = 0.0
    other_cyrillic = 0.0

    for text, weight in weighted_texts:
        text = _clean_for_language(text)
        for ch in text:
            if not ch.isalpha():
                continue
            script = _script_for_char(ch)
            script_letters[script] += weight
            total_letters += weight
            if script == "cyrillic" and ch in OTHER_CYRILLIC:
                other_cyrillic += weight
        for match in _WORD_RE.finditer(text):
            normalized = _normalize_word(match.group(0))
            words[normalized] += weight
            total_words += weight

    cyr = script_letters.get("cyrillic", 0.0)
    lat = script_letters.get("latin", 0.0)
    hebrew = script_letters.get("hebrew", 0.0)
    arabic = script_letters.get("arabic", 0.0)
    greek = script_letters.get("greek", 0.0)
    cjk = script_letters.get("cjk", 0.0)
    other_script = script_letters.get("other_script", 0.0)
    other = script_letters.get("other", 0.0)
    non_ru_en = hebrew + arabic + greek + cjk + other_script + other

    details = {
        "letters": round(total_letters, 1),
        "cyrillic": round(cyr, 1),
        "latin": round(lat, 1),
        "other_scripts": round(non_ru_en, 1),
        "words": round(total_words, 1),
    }

    if total_letters < 12:
        details["reason"] = "too little text"
        return LanguageResult("UNKNOWN", 0.25, details)

    non_ru_en_ratio = non_ru_en / max(total_letters, 1.0)
    if non_ru_en_ratio >= 0.25 and non_ru_en >= 12:
        details["reason"] = "substantial non-RU/EN script"
        details["other_script_ratio"] = round(non_ru_en_ratio, 3)
        return LanguageResult("OTHER", min(0.98, 0.55 + non_ru_en_ratio * 0.45), details)

    # A text made only of a non-Latin/Cyrillic script (Hebrew, Arabic, CJK).
    if cyr == 0 and lat == 0:
        if non_ru_en >= 12:
            details["reason"] = "only non-RU/EN script"
            return LanguageResult("OTHER", 0.9, details)
        details["reason"] = "no usable letters"
        return LanguageResult("UNKNOWN", 0.2, details)

    ru_stop = sum(weight for word, weight in words.items() if word in RU_STOPWORDS)
    en_stop = sum(weight for word, weight in words.items() if word in EN_STOPWORDS)
    details["ru_stopwords"] = round(ru_stop, 1)
    details["en_stopwords"] = round(en_stop, 1)

    # Non-Russian Cyrillic (Ukrainian, Serbian, ...) should not silently become
    # Russian.  The check is conservative: occasional quoted letters are fine.
    if cyr >= 20:
        other_cyr_ratio = other_cyrillic / cyr
        details["other_cyrillic_ratio"] = round(other_cyr_ratio, 3)
        if other_cyr_ratio >= 0.08 and other_cyrillic >= 5:
            details["reason"] = "non-Russian Cyrillic letters"
            return LanguageResult("OTHER", 0.8, details)

    if cyr == 0:
        if lat >= 12:
            details["reason"] = "Latin script"
            return LanguageResult("EN", min(0.99, 0.7 + min(0.25, lat / 1200)), details)
        details["reason"] = "too little Latin text"
        return LanguageResult("UNKNOWN", 0.3, details)

    if lat == 0:
        if cyr >= 12:
            details["reason"] = "Cyrillic script"
            return LanguageResult("RU", min(0.99, 0.7 + min(0.25, cyr / 1200)), details)
        details["reason"] = "too little Cyrillic text"
        return LanguageResult("UNKNOWN", 0.3, details)

    share_ru = cyr / (cyr + lat)
    share_en = lat / (cyr + lat)
    details["ru_share"] = round(share_ru, 3)
    details["en_share"] = round(share_en, 3)

    # Function words can override raw script ratio: Russian sentences often
    # contain dozens of English product names, while a truly bilingual channel
    # has function words in both languages.
    if share_ru >= 0.80:
        details["reason"] = "Cyrillic strongly dominates"
        return LanguageResult("RU", min(0.98, 0.62 + (share_ru - 0.5)), details)
    if share_en >= 0.80:
        details["reason"] = "Latin strongly dominates"
        return LanguageResult("EN", min(0.98, 0.62 + (share_en - 0.5)), details)

    if ru_stop >= 2 and en_stop >= 2 and share_ru >= 0.18 and share_en >= 0.18:
        details["reason"] = "Russian and English function words are both present"
        margin = abs(share_ru - share_en)
        return LanguageResult("MULTI", min(0.95, 0.58 + margin), details)
    if ru_stop >= 2 and en_stop < 2 and share_ru >= 0.30:
        details["reason"] = "Russian function words dominate"
        return LanguageResult("RU", min(0.97, 0.72 + min(0.2, ru_stop / 80)), details)
    if en_stop >= 2 and ru_stop < 2 and share_en >= 0.30:
        details["reason"] = "English function words dominate"
        return LanguageResult("EN", min(0.97, 0.72 + min(0.2, en_stop / 80)), details)

    if share_ru >= 0.65:
        details["reason"] = "Cyrillic dominates"
        return LanguageResult("RU", min(0.98, 0.6 + (share_ru - 0.5)), details)
    if share_en >= 0.65:
        details["reason"] = "Latin dominates"
        return LanguageResult("EN", min(0.98, 0.6 + (share_en - 0.5)), details)

    if cyr >= 18 and lat >= 18:
        details["reason"] = "substantial Russian and English text"
        margin = abs(share_ru - share_en)
        return LanguageResult("MULTI", min(0.95, 0.55 + margin), details)

    # Small minority script: pick the dominant language rather than MULTI.
    if share_ru >= share_en:
        details["reason"] = "Cyrillic majority with minor Latin inclusions"
        return LanguageResult("RU", 0.62, details)
    details["reason"] = "Latin majority with minor Cyrillic inclusions"
    return LanguageResult("EN", 0.62, details)


def detect_text_language(text: str) -> LanguageResult:
    return detect_language(title="", about="", posts=[text])
