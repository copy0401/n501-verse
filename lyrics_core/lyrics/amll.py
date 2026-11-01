"""AMLL community TTML lyrics matched through the NetEase catalogue."""

from __future__ import annotations

import re

from . import netease
from .artifact import LyricsArtifact
from .http import USER_AGENT, LyricsSession, LyricsTimeout
from .match import MatchEvidence, TrackMetadata
from .payload import read_text_capped
from .ttml_parser import parse_ttml_payload as parse_payload

TTML_URL = "https://raw.githubusercontent.com/amll-dev/amll-ttml-db/refs/heads/main/ncm-lyrics/{song_id}.ttml"
MAX_TTML_FETCHES = 3
HEADERS = {"User-Agent": USER_AGENT}
TIMEOUT = LyricsTimeout(6.0)


async def fetch_ttml(session: LyricsSession, song_id: str) -> str | None:
    if re.fullmatch(r"[0-9]{1,20}", song_id) is None:
        return None
    async with session.get(TTML_URL.format(song_id=song_id), headers=HEADERS, timeout=TIMEOUT) as response:
        if response.status == 404:
            return None
        response.raise_for_status()
        return await read_text_capped(response, "AMLL")


async def _artifact_for_match(session: LyricsSession, match: MatchEvidence) -> LyricsArtifact | None:
    text = await fetch_ttml(session, match.candidate.song_id)
    if text is None:
        return None
    payload = {"ttml": text}
    lines = parse_payload(payload)
    if not lines:
        return None
    candidate = match.candidate
    return LyricsArtifact(
        provider="amll", provider_song_id=candidate.song_id,
        title=candidate.title, artist=candidate.artist, album=candidate.album,
        duration_s=candidate.duration_s, payload=payload, lines=lines,
        confidence=match.confidence,
    )


async def fetch_artifact(session: LyricsSession, track: TrackMetadata, *, fuzzy: bool = False) -> LyricsArtifact | None:
    return await netease.fetch_matched(session, track, _artifact_for_match, fuzzy=fuzzy, max_fetches=MAX_TTML_FETCHES)
