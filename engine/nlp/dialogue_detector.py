"""Dialogue detector — classify text segments as DIALOGUE or NARRATION.

Uses rule-based detection with Vietnamese/Chinese/English quotation patterns
and speech verb recognition.
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class SegmentType(str, Enum):
    DIALOGUE = "dialogue"
    NARRATION = "narration"


@dataclass
class Segment:
    text: str
    segment_type: SegmentType
    speaker: Optional[str] = None
    emotion: Optional[str] = None
    confidence: float = 1.0

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "type": self.segment_type.value,
            "speaker": self.speaker,
            "emotion": self.emotion,
            "confidence": self.confidence,
        }


# ── Quotation patterns ──

# Vietnamese/Chinese quotes: «» "" '' 「」 『』
QUOTE_PATTERNS = [
    re.compile(r'["\u201c](.*?)["\u201d]', re.DOTALL),
    re.compile(r"['\u2018](.*?)['\u2019]", re.DOTALL),
    re.compile(r"\u00ab(.*?)\u00bb", re.DOTALL),  # « »
    re.compile(r"\u300c(.*?)\u300d", re.DOTALL),  # 「 」
    re.compile(r"\u300e(.*?)\u300f", re.DOTALL),  # 『 』
]

# Dash dialogue (common in Vietnamese novels): — or - at start of line
DASH_DIALOGUE_RE = re.compile(r"^[\u2014\u2013\-]\s*(.+)", re.MULTILINE)

# ── Speech verbs (Vietnamese) ──

SPEECH_VERBS_VI = {
    "nói", "hỏi", "đáp", "kêu", "thét", "gọi", "la", "quát",
    "thì thầm", "lẩm bẩm", "reo", "cười", "khóc", "than",
    "bảo", "mắng", "chửi", "van", "xin", "nhắc", "giải thích",
    "trả lời", "phản đối", "đồng ý", "lên tiếng", "buột miệng",
    "thốt", "rít", "gào", "rên", "rủa", "nguyền", "nạt",
    "khẽ nói", "nói nhỏ", "nói lớn", "nói to",
}

SPEECH_VERB_RE = re.compile(
    r"(\w+)\s+(" + "|".join(re.escape(v) for v in sorted(SPEECH_VERBS_VI, key=len, reverse=True)) + r")\s*[:：,，]?\s*$",
    re.MULTILINE,
)

# Pattern: "Name + speech_verb" before or after dialogue
SPEAKER_BEFORE_RE = re.compile(
    r"([\w\s]{2,20})\s+(?:" + "|".join(re.escape(v) for v in sorted(SPEECH_VERBS_VI, key=len, reverse=True)) + r")\s*[:：,，]?\s*$"
)


def detect_segments(text: str) -> list[Segment]:
    """Split text into DIALOGUE and NARRATION segments.

    Multi-pass approach:
    1. Split by paragraphs
    2. Check each paragraph for quotation marks or dash dialogue
    3. Detect speech verbs for speaker attribution
    """
    paragraphs = _split_paragraphs(text)
    segments = []

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        seg = _classify_paragraph(para)
        segments.append(seg)

    # Post-process: try to attribute speakers to dialogue
    _attribute_speakers(segments)

    return segments


def _split_paragraphs(text: str) -> list[str]:
    """Split text into paragraphs by double newlines or single newlines."""
    # First try double newlines
    parts = re.split(r"\n\s*\n", text)
    if len(parts) >= 2:
        return parts

    # Fall back to single newlines
    return text.split("\n")


def _classify_paragraph(text: str) -> Segment:
    """Classify a single paragraph as dialogue or narration."""
    stripped = text.strip()

    # Check for quoted speech
    for pattern in QUOTE_PATTERNS:
        if pattern.search(stripped):
            return Segment(text=stripped, segment_type=SegmentType.DIALOGUE, confidence=0.95)

    # Check for dash dialogue
    if DASH_DIALOGUE_RE.match(stripped):
        return Segment(text=stripped, segment_type=SegmentType.DIALOGUE, confidence=0.9)

    # Check if paragraph contains speech verbs near its end (lead-in to dialogue)
    if SPEECH_VERB_RE.search(stripped):
        return Segment(text=stripped, segment_type=SegmentType.NARRATION, confidence=0.8)

    # Default: narration
    return Segment(text=stripped, segment_type=SegmentType.NARRATION, confidence=0.85)


def _attribute_speakers(segments: list[Segment]):
    """Try to figure out who is speaking based on surrounding narration."""
    last_mentioned_name = None

    for i, seg in enumerate(segments):
        if seg.segment_type == SegmentType.NARRATION:
            # Look for names + speech verbs
            match = SPEAKER_BEFORE_RE.search(seg.text)
            if match:
                last_mentioned_name = match.group(1).strip()

        elif seg.segment_type == SegmentType.DIALOGUE and not seg.speaker:
            # Check previous narration segment for speaker
            if i > 0 and segments[i - 1].segment_type == SegmentType.NARRATION:
                match = SPEAKER_BEFORE_RE.search(segments[i - 1].text)
                if match:
                    seg.speaker = match.group(1).strip()

            # Fallback: use last mentioned name
            if not seg.speaker and last_mentioned_name:
                seg.speaker = last_mentioned_name
                seg.confidence = min(seg.confidence, 0.6)
