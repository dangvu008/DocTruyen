"""Named Entity Recognition — extract character names from text.

Supports Vietnamese (underthesea), English/Chinese (spaCy), and regex fallback.
"""

import re
from collections import Counter
from typing import Optional

# Try to import NLP libraries
try:
    from underthesea import ner as vi_ner

    HAS_UNDERTHESEA = True
except ImportError:
    HAS_UNDERTHESEA = False

try:
    import spacy

    HAS_SPACY = True
except ImportError:
    HAS_SPACY = False

# ── Vietnamese name patterns ──

# Common Vietnamese novel name patterns (2-4 syllables, capitalized)
VI_NAME_RE = re.compile(
    r"\b([A-ZÀÁẢÃẠĂẮẰẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ]"
    r"[a-zàáảãạăắằẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]*"
    r"(?:\s+[A-ZÀÁẢÃẠĂẮẰẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ]"
    r"[a-zàáảãạăắằẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]*){1,4})\b"
)

# Chinese-style names transliterated to Vietnamese (2-4 syllables)
ZH_VI_NAME_RE = re.compile(
    r"\b([A-ZÀÁẢÃẠ][a-zàáảãạăắằẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]+"
    r"(?:\s+[A-ZÀÁẢÃẠ][a-zàáảãạăắằẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ]+){1,3})\b"
)

# Common non-name words to filter out
STOP_NAMES = {
    "Nhưng", "Trong", "Ngoài", "Trên", "Dưới", "Chương", "Hồi",
    "Lúc", "Khi", "Nếu", "Tuy", "Mặc", "Vậy", "Thế", "Đây",
    "Này", "Kia", "Đó", "Bên", "Phía", "Theo", "Từ", "Với",
    "Chapter", "The", "And", "But", "Then", "When", "This",
}


def extract_characters(text: str, lang: str = "vi") -> list[dict]:
    """Extract character names from text.

    Returns:
        [{"name": str, "count": int, "positions": [int, ...]}, ...]
    """
    names: Counter = Counter()

    if lang == "vi":
        names = _extract_vi(text)
    elif lang in ("en", "zh") and HAS_SPACY:
        names = _extract_spacy(text, lang)
    else:
        names = _extract_regex(text)

    # Sort by frequency
    result = []
    for name, count in names.most_common():
        if name not in STOP_NAMES and len(name) > 2 and count >= 2:
            result.append({"name": name, "count": count})

    return result


def _extract_vi(text: str) -> Counter:
    """Extract Vietnamese names using underthesea or regex fallback."""
    names = Counter()

    if HAS_UNDERTHESEA:
        try:
            entities = vi_ner(text)
            for word, _, _, label in entities:
                if label in ("B-PER", "I-PER"):
                    names[word] += 1
        except Exception:
            pass

    # Always also run regex to catch names underthesea might miss
    regex_names = _extract_regex(text)
    names.update(regex_names)

    return names


def _extract_spacy(text: str, lang: str) -> Counter:
    """Extract names using spaCy."""
    names = Counter()
    model_name = "en_core_web_sm" if lang == "en" else "zh_core_web_sm"

    try:
        nlp = spacy.load(model_name)
        doc = nlp(text[:100000])  # Limit for performance
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                names[ent.text.strip()] += 1
    except Exception:
        names = _extract_regex(text)

    return names


def _extract_regex(text: str) -> Counter:
    """Fallback regex-based name extraction."""
    names = Counter()

    for pattern in [VI_NAME_RE, ZH_VI_NAME_RE]:
        for match in pattern.finditer(text):
            name = match.group(1).strip()
            if name not in STOP_NAMES and 2 <= len(name.split()) <= 5:
                names[name] += 1

    return names


def detect_gender(name: str, context: str = "") -> Optional[str]:
    """Heuristic gender detection from Vietnamese context clues."""
    male_indicators = {"chàng", "anh", "ông", "lão", "hắn", "gã", "đại ca", "thiếu hiệp"}
    female_indicators = {"nàng", "cô", "bà", "thị", "nương", "tiểu thư", "cô nương", "muội"}

    context_lower = context.lower()
    name_lower = name.lower()

    for indicator in male_indicators:
        if f"{indicator} {name_lower}" in context_lower or f"{name_lower} {indicator}" in context_lower:
            return "male"

    for indicator in female_indicators:
        if f"{indicator} {name_lower}" in context_lower or f"{name_lower} {indicator}" in context_lower:
            return "female"

    return None
