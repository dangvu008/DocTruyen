"""Character graph — track character appearances and relationships."""

import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Optional

from .ner import detect_gender, extract_characters


@dataclass
class CharacterInfo:
    name: str
    count: int = 0
    gender: Optional[str] = None
    aliases: list[str] = field(default_factory=list)
    co_occurrences: Counter = field(default_factory=Counter)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "count": self.count,
            "gender": self.gender,
            "aliases": self.aliases,
        }


class CharacterGraph:
    """Tracks characters across chapters, builds frequency rankings."""

    def __init__(self):
        self.characters: dict[str, CharacterInfo] = {}

    def analyze_text(self, text: str, lang: str = "vi"):
        """Extract and track characters from a text block."""
        raw_chars = extract_characters(text, lang)

        for char_data in raw_chars:
            name = char_data["name"]
            count = char_data["count"]

            if name in self.characters:
                self.characters[name].count += count
            else:
                gender = detect_gender(name, text)
                self.characters[name] = CharacterInfo(
                    name=name, count=count, gender=gender
                )

        # Track co-occurrences (characters in same paragraph)
        self._track_cooccurrences(text)

    def _track_cooccurrences(self, text: str):
        """Track which characters appear in the same paragraphs."""
        paragraphs = text.split("\n\n")
        char_names = list(self.characters.keys())

        for para in paragraphs:
            present = [name for name in char_names if name in para]
            for i, name_a in enumerate(present):
                for name_b in present[i + 1 :]:
                    self.characters[name_a].co_occurrences[name_b] += 1
                    self.characters[name_b].co_occurrences[name_a] += 1

    def get_ranked(self, limit: int = 20) -> list[CharacterInfo]:
        """Get characters ranked by frequency."""
        return sorted(self.characters.values(), key=lambda c: c.count, reverse=True)[:limit]

    def get_top_n(self, n: int = 5) -> list[CharacterInfo]:
        """Get top N main characters for voice assignment."""
        return self.get_ranked(limit=n)

    def merge_aliases(self, primary: str, alias: str):
        """Merge an alias into a primary character."""
        if primary in self.characters and alias in self.characters:
            primary_char = self.characters[primary]
            alias_char = self.characters.pop(alias)
            primary_char.count += alias_char.count
            primary_char.aliases.append(alias)
            primary_char.co_occurrences.update(alias_char.co_occurrences)

    def suggest_voice_assignments(self) -> list[dict]:
        """Suggest automatic voice assignments for top characters.

        Returns list of {"name", "rank", "suggested_voice_type"}.
        """
        top = self.get_ranked(limit=10)
        assignments = []

        for rank, char in enumerate(top, 1):
            if rank <= 5:
                # Top 5 get individual voice profiles
                if char.gender == "female":
                    voice_type = "female_young" if rank <= 3 else "female_mature"
                elif char.gender == "male":
                    voice_type = "male_young" if rank <= 3 else "male_old"
                else:
                    voice_type = "neutral"
            else:
                # Lower-ranked: generic pool
                voice_type = f"generic_{rank}"

            assignments.append({
                "name": char.name,
                "rank": rank,
                "gender": char.gender,
                "count": char.count,
                "suggested_voice_type": voice_type,
            })

        return assignments

    def to_dict(self) -> dict:
        return {
            name: info.to_dict() for name, info in self.characters.items()
        }
