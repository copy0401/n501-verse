"""BiniLyrics community TTML provider."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from .artifact import LyricsArtifact
from .artist_grammar import primary_artist
from .http import USER_AGENT, LyricsHttpError, LyricsSession, LyricsTimeout
from .match import Candidate, TrackMetadata, ranked_matches
from .payload import read_json_capped, read_text_capped
from .ttml_parser import parse_ttml_payload as parse_payload

SEARCH_URL = "https://lyrics-api.binimum.org/"
TTML_ORIGINS = frozenset({"https://lyrics-storage.binimum.org", "https://lrc.red"})
MAX_TTML_FETCHES = 3
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = LyricsTimeout(6.0)


@dataclass(frozen=True)
class Record:
    song_id: str
    title: str
    artist: str
    album: str
    duration_s: float | None
    lyrics_url: str


def _record(item: object) -> Record | None:
    if not isinstance(item, dict):
        return None
    song_id = item.get("id")
    title, artist, url = item.get("track_name"), item.get("artist_name"), item.get("lyricsUrl")
    if not ((isinstance(song_id, str) and song_id) or type(song_id) is int):
        return None
    if not isinstance(title, str) or not isinstance(artist, str) or not isinstance(url, str):
        return None
    parts = urlsplit(url)
    if f"{parts.scheme}://{parts.netloc}" not in TTML_ORIGINS:
        return None
    duration = item.get("duration")
    return Record(str(song_id), title, artist,
                  item["album_name"] if isinstance(item.get("album_name"), str) else "",
                  duration if isinstance(duration, (int, float)) and duration > 0 else None, url)


async def lookup(session: LyricsSession, track: TrackMetadata) -> list[Record]:
    if not track.title.strip() or not track.artist.strip():
        return []
    params = {"track": track.title, "artist": primary_artist(track.artist)}
    async with session.get(SEARCH_URL, params=params, headers=HEADERS, timeout=TIMEOUT) as response:
        if response.status == 404:
            return []
        response.raise_for_status()
        data = await read_json_capped(response, "BiniLyrics")
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ValueError("BiniLyrics search response has no results list")
    return [record for item in data["results"] if (record := _record(item)) is not None]


async def fetch_artifact(session: LyricsSession, track: TrackMetadata, *, fuzzy: bool = False) -> LyricsArtifact | None:
    records = await lookup(session, track)
    candidates = [Candidate(r.song_id, r.title, r.artist, r.duration_s, album=r.album) for r in records]
    by_candidate = dict(zip(candidates, records, strict=True))
    first_error: LyricsHttpError | ValueError | TimeoutError | None = None
    failed = 0
    matches = ranked_matches(candidates, track, fuzzy=fuzzy)[:MAX_TTML_FETCHES]
    for match in matches:
        record = by_candidate[match.candidate]
        try:
            async with session.get(record.lyrics_url, headers=HEADERS, timeout=TIMEOUT) as response:
                response.raise_for_status()
                text = await read_text_capped(response, "BiniLyrics")
            payload = {"ttml": text}
            lines = parse_payload(payload)
        except (LyricsHttpError, ValueError, TimeoutError) as exc:
            failed += 1
            if first_error is None:
                first_error = exc
            continue
        if lines:
            return LyricsArtifact(
                provider="binilyrics", provider_song_id=record.song_id,
                title=record.title, artist=record.artist, album=record.album,
                duration_s=record.duration_s, payload=payload, lines=lines,
                confidence=match.confidence,
            )
    if first_error is not None and failed == len(matches):
        raise first_error
    return None
