"""Emotion tagger — map dialogue text to Fish Speech emotion markers.

Converts Vietnamese emotional cues (keywords, punctuation, speech verbs)
into Fish Speech compatible emotion tags like (angry), (sad), (excited).
"""

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class EmotionResult:
    primary: str  # Main emotion tag
    secondary: Optional[str] = None  # Optional modifier
    confidence: float = 0.5

    def to_fish_tag(self) -> str:
        """Convert to Fish Speech emotion marker format."""
        parts = [f"({self.primary})"]
        if self.secondary:
            parts.append(f"({self.secondary})")
        return " ".join(parts)


# ── Keyword → Emotion mappings ──

EMOTION_KEYWORDS = {
    # Angry
    "angry": {
        "keywords": ["tức giận", "giận dữ", "phẫn nộ", "nổi giận", "căm hận", "thù hận"],
        "verbs": ["quát", "mắng", "chửi", "nạt", "gào", "rít", "rủa", "nguyền"],
    },
    # Sad
    "sad": {
        "keywords": ["buồn", "đau khổ", "thương tâm", "bi thương", "sầu", "thảm"],
        "verbs": ["khóc", "than", "nức nở", "rên", "van"],
    },
    # Happy / Excited
    "excited": {
        "keywords": ["vui", "sung sướng", "hạnh phúc", "phấn khích", "hào hứng", "mừng rỡ"],
        "verbs": ["reo", "hô", "cười lớn", "cười ha hả"],
    },
    # Calm
    "calm": {
        "keywords": ["bình tĩnh", "điềm đạm", "trầm tĩnh", "nhẹ nhàng", "từ tốn"],
        "verbs": ["khẽ nói", "nói nhỏ", "thì thầm"],
    },
    # Fear
    "fearful": {
        "keywords": ["sợ", "kinh hãi", "hoảng sợ", "run rẩy", "khiếp đảm", "hãi hùng"],
        "verbs": ["run run", "lắp bắp", "kêu"],
    },
    # Surprised
    "surprised": {
        "keywords": ["ngạc nhiên", "kinh ngạc", "sửng sốt", "bất ngờ", "choáng"],
        "verbs": ["thốt", "buột miệng", "la"],
    },
    # Confident / Authoritative
    "confident": {
        "keywords": ["tự tin", "uy nghiêm", "đường hoàng", "kiêu hãnh", "ngạo nghễ"],
        "verbs": ["tuyên bố", "phán", "ra lệnh"],
    },
}

# ── Speech style modifiers ──

STYLE_MODIFIERS = {
    "shouting": ["thét", "gào", "la lớn", "hét", "nói lớn", "nói to", "hô lớn"],
    "whispering": ["thì thầm", "nói nhỏ", "khẽ nói", "rỉ tai", "lẩm bẩm"],
    "soft tone": ["nhẹ nhàng", "dịu dàng", "êm ái", "từ tốn"],
    "cold tone": ["lạnh lùng", "băng giá", "vô cảm", "lãnh đạm"],
}

# ── Punctuation signals ──

EXCLAIM_RE = re.compile(r"!{2,}")  # Multiple exclamation = strong emotion
QUESTION_RE = re.compile(r"\?{2,}")  # Multiple question = shock/disbelief
ELLIPSIS_RE = re.compile(r"\.{3,}")  # Trailing off = hesitation/sadness


def tag_emotion(text: str, context: str = "") -> EmotionResult:
    """Analyze text and return emotion tags for Fish Speech.

    Args:
        text: The dialogue text to analyze
        context: Surrounding narration for additional cues

    Returns:
        EmotionResult with primary emotion and optional modifier
    """
    combined = f"{context} {text}".lower()
    scores: dict[str, float] = {}

    # Score based on keywords and verbs
    for emotion, patterns in EMOTION_KEYWORDS.items():
        score = 0.0
        for kw in patterns["keywords"]:
            if kw in combined:
                score += 1.0
        for verb in patterns["verbs"]:
            if verb in combined:
                score += 1.5  # Verbs are stronger signals
        scores[emotion] = score

    # Punctuation boosts
    if EXCLAIM_RE.search(text):
        for e in ["angry", "excited", "surprised"]:
            scores[e] = scores.get(e, 0) + 0.5
    if QUESTION_RE.search(text):
        scores["surprised"] = scores.get("surprised", 0) + 0.5
    if ELLIPSIS_RE.search(text):
        for e in ["sad", "fearful"]:
            scores[e] = scores.get(e, 0) + 0.3

    # Find best emotion
    if not scores or max(scores.values()) == 0:
        return EmotionResult(primary="calm", confidence=0.3)

    best_emotion = max(scores, key=scores.get)
    best_score = scores[best_emotion]
    confidence = min(1.0, best_score / 3.0)

    # Find style modifier
    modifier = _detect_modifier(combined)

    return EmotionResult(
        primary=best_emotion, secondary=modifier, confidence=confidence
    )


def _detect_modifier(text: str) -> Optional[str]:
    """Detect speech style modifier."""
    for modifier, keywords in STYLE_MODIFIERS.items():
        for kw in keywords:
            if kw in text:
                return modifier
    return None


def inject_emotion_tags(text: str, emotion: EmotionResult) -> str:
    """Prepend Fish Speech emotion markers to text.

    Example: "(excited) (shouting) Vô chiêu thắng hữu chiêu!"
    """
    tag = emotion.to_fish_tag()
    return f"{tag} {text}"
