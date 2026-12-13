"""Deterministic text statistics shared by the CLI and the tests."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

# A word is a run of lowercase letters, digits or apostrophes after lowercasing.
WORD_PATTERN = re.compile(r"[a-z0-9']+")

MIN_TOP_WORDS = 1
MAX_TOP_WORDS = 50


@dataclass(frozen=True)
class TextStats:
    """Immutable result of :func:`analyze`."""

    lines: int
    words: int
    characters: int
    unique_words: int
    top_words: tuple[tuple[str, int], ...]

    def as_dict(self) -> dict[str, object]:
        """Return a JSON-serialisable representation with stable key names."""
        return {
            "lines": self.lines,
            "words": self.words,
            "characters": self.characters,
            "unique_words": self.unique_words,
            "top_words": [[word, count] for word, count in self.top_words],
        }


def analyze(text: str, top: int = 3) -> TextStats:
    """Return deterministic statistics for ``text``.

    Words are lowercased and matched with :data:`WORD_PATTERN`. Ties in
    frequency break alphabetically so the output never depends on dict order.
    ``top`` is bounded to ``MIN_TOP_WORDS``-``MAX_TOP_WORDS``; anything else
    raises :class:`ValueError` before any work is done.
    """
    if not MIN_TOP_WORDS <= top <= MAX_TOP_WORDS:
        raise ValueError(f"top must be between {MIN_TOP_WORDS} and {MAX_TOP_WORDS}, got {top}")

    counts = Counter(WORD_PATTERN.findall(text.lower()))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:top]
    return TextStats(
        lines=len(text.splitlines()),
        words=sum(counts.values()),
        characters=len(text),
        unique_words=len(counts),
        top_words=tuple(ranked),
    )
