"""Better Lyrics Unison synchronized-lyrics provider."""

from __future__ import annotations

from collections.abc import Mapping

from .artifact import LyricsArtifact
from .artist_grammar import primary_artist
from .http import USER_AGENT, LyricsSession, LyricsTimeout
from .lrc_parser import parse_lrc
from .match import Candidate, MatchConfidence, TrackMetadata, evaluate_match
from .models import LyricLine
from .payload import read_json_capped
from .ttml_parser import parse_ttml

LYRICS_URL = "https://unison.boidu.dev/lyrics"
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = LyricsTimeout(6.0)


def parse_payload(payload: Mapping[str, str]) -> tuple[LyricLine, ...]:
    fmt = payload.get("format")
    if fmt == "ttml":
        return tuple(parse_ttml(payload.get("lyrics", "")))
    if fmt == "lrc":
        return tuple(parse_lrc(payload.get("lyrics", "")))
    return ()


async def fetch_artifact(session: LyricsSession, track: TrackMetadata, *, fuzzy: bool = False) -> LyricsArtifact | None:
    if not track.title.strip() or not track.artist.strip():
        return None
    params = {"song": track.title, "artist": primary_artist(track.artist)}
    async with session.get(LYRICS_URL, params=params, headers=HEADERS, timeout=TIMEOUT) as response:
        if response.status == 404:
            return None
        response.raise_for_status()
        result = await read_json_capped(response, "Unison")
    if not isinstance(result, dict) or result.get("success") is not True or not isinstance(result.get("data"), dict):
        raise ValueError("Unison response has no successful data")
    data = result["data"]
    fmt = data.get("format")
    if fmt not in ("ttml", "lrc"):
        return None
    song_id = data.get("id")
    song, artist, text = data.get("song"), data.get("artist"), data.get("lyrics")
    if song_id is None or not str(song_id) or not isinstance(song, str) or not isinstance(artist, str) or not isinstance(text, str):
        raise ValueError("Unison lyrics metadata is invalid")
    album = data.get("album") if isinstance(data.get("album"), str) else ""
    duration = data.get("duration")
    duration = duration if isinstance(duration, (int, float)) and duration > 0 else None
    evidence = evaluate_match(Candidate(str(song_id), song, artist, duration, album=album), track, fuzzy=fuzzy)
    if evidence.confidence is MatchConfidence.NONE:
        return None
    payload = {"format": fmt, "lyrics": text}
    lines = parse_payload(payload)
    if not lines:
        return None
    return LyricsArtifact(
        provider="unison", provider_song_id=str(song_id), title=song,
        artist=artist, album=album, duration_s=duration, payload=payload,
        lines=lines, confidence=evidence.confidence,
    )
