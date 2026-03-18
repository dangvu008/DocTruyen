"""Plain text parser — splits TXT files into chapters."""

import re
from typing import Optional


# Vietnamese/Chinese chapter patterns
CHAPTER_PATTERNS = [
    re.compile(r"^(Chương|CHƯƠNG)\s+(\d+)", re.MULTILINE),
    re.compile(r"^(Hồi|HỒI)\s+(\d+)", re.MULTILINE),
    re.compile(r"^(Chapter|CHAPTER)\s+(\d+)", re.MULTILINE | re.IGNORECASE),
    re.compile(r"^第\s*([一二三四五六七八九十百千\d]+)\s*章", re.MULTILINE),
    re.compile(r"^={3,}\s*$", re.MULTILINE),  # separator lines
]


def parse_txt(text: str, filename: Optional[str] = None) -> dict:
    """Parse plain text into chapters.

    Returns:
        {
            "title": str,
            "author": None,
            "chapters": [{"num": int, "title": str, "text": str}, ...]
        }
    """
    title = filename or "Untitled"
    if title.endswith(".txt"):
        title = title[:-4]

    chapters = _split_chapters(text)

    if not chapters:
        # No chapter markers found — treat entire text as one chapter
        chapters = [{"num": 1, "title": "Toàn bộ", "text": text.strip()}]

    return {"title": title, "author": None, "chapters": chapters}


def _split_chapters(text: str) -> list[dict]:
    """Find chapter boundaries and split text."""
    splits = []

    for pattern in CHAPTER_PATTERNS:
        matches = list(pattern.finditer(text))
        if len(matches) >= 2:
            # Use this pattern
            for i, match in enumerate(matches):
                start = match.start()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                chapter_text = text[start:end].strip()

                # Extract chapter title (first line)
                first_line = chapter_text.split("\n", 1)[0].strip()
                body = chapter_text.split("\n", 1)[1].strip() if "\n" in chapter_text else ""

                splits.append({
                    "num": i + 1,
                    "title": first_line,
                    "text": body,
                })
            break

    # Fallback: split by double newlines if text is long enough
    if not splits and len(text) > 5000:
        paragraphs = re.split(r"\n\s*\n\s*\n", text)
        if len(paragraphs) >= 3:
            chunk_size = max(1, len(paragraphs) // 10)
            for i in range(0, len(paragraphs), chunk_size):
                chunk = "\n\n".join(paragraphs[i : i + chunk_size]).strip()
                if chunk:
                    splits.append({
                        "num": len(splits) + 1,
                        "title": f"Phần {len(splits) + 1}",
                        "text": chunk,
                    })

    return splits
