"""Explicit translation alignment transforms for canonical lyric documents."""

from __future__ import annotations

import math
import re
from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import replace

from .models import LyricLine, LyricsDocument


def valid_translation_language(language: str) -> bool:
    """Bounded ASCII language tag, without inferring an unknown language."""
    return isinstance(language, str) and len(language) <= 64 and bool(
        re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", language))


def translation_language_matches(language: str, target: str) -> bool:
    """Match supported targets conservatively, including explicit script tags."""
    if not valid_translation_language(language):
        return False
    parts = language.lower().split("-")
    if any(len(part) == 1 for part in parts[1:]):
        return False  # Extensions/private use do not establish a plain target-language track.
    scripts = [part for part in parts[1:] if len(part) == 4 and part.isalpha()]
    if target in ("en", "ru"):
        return parts[0] == target and all(
            script == ("latn" if target == "en" else "cyrl") for script in scripts)
    if target == "zh-Hans" and parts[0] == "zh":
        if scripts:
            return all(script == "hans" for script in scripts) and not any(
                part in ("tw", "hk", "mo") for part in parts[1:])
        return len(parts) == 2 and parts[1] in ("cn", "sg")
    if target == "zh-Hant" and parts[0] == "zh":
        if scripts:
            return all(script == "hant" for script in scripts) and not any(
                part in ("cn", "sg") for part in parts[1:])
        return len(parts) == 2 and parts[1] in ("tw", "hk", "mo")
    return False


class TranslationMerger:
    """Apply timestamp or positional translation alignment with one contract."""

    def __init__(self, tolerance_s: float = 0.4) -> None:
        if not math.isfinite(tolerance_s) or tolerance_s < 0.0:
            raise ValueError("translation tolerance must be finite and non-negative")
        self._tolerance_s = tolerance_s

    @property
    def tolerance_s(self) -> float:
        """Return the maximum timestamp distance accepted by this merger."""
        return self._tolerance_s

    def merge_by_timestamp(
        self,
        base: Sequence[LyricLine],
        translation: Sequence[LyricLine],
    ) -> tuple[LyricLine, ...]:
        """Attach the nearest translation line without quadratic scanning."""
        if not translation:
            return tuple(base)
        ordered = sorted(translation, key=lambda item: item.start)
        starts = [item.start for item in ordered]
        output: list[LyricLine] = []
        for line in base:
            index = bisect_left(starts, line.start)
            best_text: str | None = None
            best_delta = self._tolerance_s
            for neighbour in (index - 1, index):
                if 0 <= neighbour < len(ordered):
                    delta = abs(starts[neighbour] - line.start)
                    if delta <= best_delta:
                        best_delta = delta
                        best_text = ordered[neighbour].text
            output.append(replace(line, translation=best_text, translations=()) if best_text else line)
        return tuple(output)

    def merge_by_index(self, document: LyricsDocument, translations: Sequence[str]) -> LyricsDocument:
        """Attach provider-returned line-ordered text without changing timing."""
        lines = tuple(
            replace(line, translation=translations[index], translations=())
            if index < len(translations)
            else line
            for index, line in enumerate(document.lines)
        )
        return replace(document, lines=lines)


__all__ = ["TranslationMerger", "translation_language_matches", "valid_translation_language"]
