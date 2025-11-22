from __future__ import annotations

from dataclasses import dataclass

from downmixer.matching import MatchQuality, MatchResult
from downmixer.types.library import Album, Artist, Playlist, Song, User


@dataclass
class AudioSearchResult:
    """Holds data about a result from a `BaseAudioProvider` instance."""

    provider: str
    match: MatchResult
    download_url: str
    original_song: Song
    result_song: Song

    @property
    def song(self) -> Song:
        """Compares the match quality with a set threshold and returns the most appropriate choice between the
        original song from Spotify or the result given by the provider.

        Returns:
            song (Song): The appropriate song object.
        """
        if self.match.quality == MatchQuality.PERFECT or self.match.quality.GREAT:
            return self.original_song
        else:
            return self.result_song


@dataclass
class LyricsSearchResult:
    """Holds data about a result from a `BaseLyricsProvider` instance."""

    provider: str
    match: MatchResult
    name: str
    artist: str
    url: str


@dataclass
class InfoSearchResult:
    """Holds data about a result from a `BaseInfoProvider` instance.

    Should always contain a raw list, optionally parsed to the internal models."""

    provider: str
    raw_list: dict
    songs: list[Song] | None = None
    artists: list[Artist] | None = None
    playlists: list[Playlist] | None = None
    albums: list[Album] | None = None
    users: list[User] | None = None
