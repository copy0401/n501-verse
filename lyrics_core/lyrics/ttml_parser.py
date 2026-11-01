"""Parse word- and line-timed TTML lyrics from community sources."""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from dataclasses import replace

from .lrc_parser import MAX_LINES
from .models import LyricLine, LyricTranslation, LyricWord


def _local(name: str) -> str:
    return name.rsplit("}", 1)[-1]


def _attr(element: ET.Element, local: str) -> str | None:
    return next((value for name, value in element.attrib.items() if _local(name) == local), None)


def _time(value: str | None) -> float | None:
    if value is None:
        return None
    units = re.fullmatch(r"(\d+(?:\.\d+)?)(s|ms)", value)
    if units:
        seconds = float(units[1]) / (1000 if units[2] == "ms" else 1)
    else:
        clock = re.fullmatch(r"(?:(\d+):)?(?:(\d+):)?(\d+(?:\.\d+)?)", value)
        if not clock:
            return None
        try:
            seconds = float(clock[3]) + 60 * int(clock[2] or clock[1] or 0) + (3600 * int(clock[1]) if clock[2] else 0)
        except ValueError:
            return None
    return seconds if math.isfinite(seconds) and seconds <= 86400 else None


def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _visible_text(element: ET.Element, *, original: bool = False) -> str:
    def parts(node: ET.Element):
        role = _attr(node, "role")
        if role in ("x-bg", "x-roman", "x-romanization") or (original and role == "x-translation"):
            return
        yield node.text or ""
        for child in node:
            yield from parts(child)
            yield child.tail or ""

    text = _collapse("".join(parts(element)))
    return text if original else text.strip()


XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _translation(element: ET.Element, language: str) -> LyricTranslation:
    # A nested conflicting run cannot be labelled as one language track.
    if any(node.get(XML_LANG) is not None
           and node.get(XML_LANG).lower() != language.lower()
           for node in element.iter()):
        language = ""
    return LyricTranslation(language, _visible_text(element))


def parse_ttml(text: str) -> list[LyricLine]:
    """Return timed lines, preserving the displayed text across word spans."""
    if not text.strip() or re.search(r"<!\s*(DOCTYPE|ENTITY)", text, re.I):
        return []
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except (ET.ParseError, ValueError):
        return []
    if _local(root.tag) != "tt":
        return []
    body = next((node for node in root.iter() if _local(node.tag) == "body"), None)
    if body is None:
        return []
    line_mode = (_attr(root, "timing") or "").lower() == "line"
    translations: dict[str, list[LyricTranslation]] = {}
    legacy_header: dict[str, str] = {}
    header = next((node for node in root.iter() if _local(node.tag) == "translations"), None)
    if header is not None:
        first_header = next((node for node in header if _local(node.tag) == "translation"), None)
        for translation in header:
            if _local(translation.tag) != "translation":
                continue
            language = translation.get(XML_LANG, "")
            for node in translation:
                if _local(node.tag) == "text" and (key := _attr(node, "for")) is not None:
                    track = _translation(node, language)
                    translations.setdefault(key, []).append(track)
                    if translation is first_header:
                        legacy_header[key] = track.text

    def paragraphs(node: ET.Element):
        if _attr(node, "role") in ("x-bg", "x-translation", "x-roman", "x-romanization"):
            return
        if _local(node.tag) == "p":
            yield node
            return
        for child in node:
            yield from paragraphs(child)

    entries = []
    for p in paragraphs(body):
        if len(entries) >= MAX_LINES:
            break
        start, end = _time(_attr(p, "begin")), _time(_attr(p, "end"))
        if start is None or end is None or end < start:
            continue
        prefix = ""
        timed: list[LyricWord] = []
        inline: list[LyricTranslation] = []

        def collect_translations(node: ET.Element) -> None:
            for child in node:
                role = _attr(child, "role")
                if role == "x-translation":
                    inline.append(_translation(child, child.get(XML_LANG, "")))
                elif role not in ("x-bg", "x-roman", "x-romanization"):
                    collect_translations(child)

        collect_translations(p)

        def joinable(chunk: str) -> str:
            # One space between words: drop leading spaces when the line so
            # far is empty or already ends with one.
            current = timed[-1].text if timed else prefix
            return chunk.lstrip(" ") if not current or current.endswith(" ") else chunk

        def append_plain(chunk: str) -> None:
            nonlocal prefix
            chunk = joinable(_collapse(chunk))
            if timed:
                timed[-1] = replace(timed[-1], text=timed[-1].text + chunk)
            else:
                prefix += chunk

        append_plain(p.text or "")
        for child in p:
            role = _attr(child, "role")
            if role is not None:
                pass  # Secondary text is collected separately, never as original words.
            else:
                chunk = _visible_text(child, original=True)
                # Original spans retain their boundary spaces and timed words.
                word_start, word_end = _time(_attr(child, "begin")), _time(_attr(child, "end"))
                if not line_mode and word_start is not None and word_end is not None and word_end >= word_start and chunk.strip():
                    timed.append(LyricWord(word_start, word_end, joinable(chunk)))
                else:
                    append_plain(chunk)
            append_plain(child.tail or "")
        if timed:
            timed[-1] = replace(timed[-1], text=timed[-1].text.rstrip(" "))
        else:
            prefix = prefix.rstrip(" ")
        line_text = prefix + "".join(word.text for word in timed)
        if not line_text:
            continue
        # Hand-timed community files slip by a few ms: AMLL's "Blinding Lights"
        # starts "can" 59 ms before the zero-length "You" ahead of it and before
        # its <p>. The helper rejects a whole document over one such word, so
        # hold each syllable at or after the previous one and widen the line
        # to its words.
        for index in range(1, len(timed)):
            floor = timed[index - 1].start
            if timed[index].start < floor:
                timed[index] = replace(timed[index], start=floor, end=max(timed[index].end, floor))
        if timed:
            start = min(start, timed[0].start)
            end = max(end, max(word.end for word in timed))
        words = ((LyricWord(None, None, prefix),) if prefix else ()) + tuple(timed) if timed else ()
        header_tracks = translations.get(_attr(p, "key") or "", [])
        # Legacy display/digests use only the first header block and direct inline text.
        first_inline = next((node for node in p if _attr(node, "role") == "x-translation"), None)
        translation_text = (_visible_text(first_inline) if first_inline is not None else "") or (
            legacy_header.get(_attr(p, "key") or "", ""))
        alternatives: list[LyricTranslation] = []
        seen: set[str] = set()
        for track in (*inline, *header_tracks):
            if track.text and track.language.lower() not in seen:
                alternatives.append(track)
                seen.add(track.language.lower())
        entries.append((start, end, line_text, translation_text, words, tuple(alternatives)))
    entries.sort(key=lambda entry: entry[0])
    return [LyricLine(i, f"L{i}", start, end, line_text, translation, words,
                      translations=alternatives)
            for i, (start, end, line_text, translation, words, alternatives) in enumerate(entries)]


def parse_ttml_payload(payload: Mapping[str, str]) -> tuple[LyricLine, ...]:
    """Replay a cached ``{"ttml": text}`` provider payload (AMLL, BiniLyrics)."""
    return tuple(parse_ttml(payload.get("ttml", "")))
