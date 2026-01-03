from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Optional, TypeVar, Union
from warnings import deprecated


from downmixer.matching import MatchQuality, MatchResult
from downmixer.types.library import *

T = TypeVar("T", bound=BaseLibraryItem)


@dataclass
class SearchResult(Generic[T]):
    """Holds data about a generic result from a provider."""

    provider: str
    result: T
    source: Optional[T] = None

    @property
    def resource_type(self) -> ResourceType:
        return type(self.result).get_resource_type()

    def __getattr__(self, name: str):
        """Delegate attribute access to the wrapped result object."""
        return getattr(self.result, name)

    def __dir__(self):
        """Include wrapped result's attributes in dir() for better introspection/IDE completion."""
        return sorted(set(super().__dir__() + list(dir(self.result))))


@deprecated("Use SearchResult instead")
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


@deprecated("Use SearchResult instead")
@dataclass
class LyricsSearchResult:
    """Holds data about a result from a `BaseLyricsProvider` instance."""

    provider: str
    match: MatchResult
    name: str
    artist: str
    url: str


@deprecated("Use SearchResult instead")
@dataclass
class InfoSearchResult:
    """Holds data about a result from a `BaseInfoProvider` instance."""

    provider: str
    original: Song | Album | Artist | Playlist | User
    result: Song | Album | Artist | Playlist | User
    match: MatchResult | None = None


@deprecated("Use SearchResult instead")
@dataclass
class InfoSearchResultList:
    """Holds data about multiple results from a `BaseInfoProvider` instance.

    Should always contain a raw list, optionally parsed to the internal models."""

    provider: str
    results: list[Song | Album | Artist | Playlist | User]

    @property
    def songs(self) -> list[Song] | None:
        parsed = [x for x in self.results if isinstance(x, Song)]
        return parsed

    @property
    def albums(self) -> list[Album] | None:
        parsed = [x for x in self.results if isinstance(x, Album)]
        return parsed

    @property
    def artists(self) -> list[Artist] | None:
        parsed = [x for x in self.results if isinstance(x, Artist)]
        return parsed

    @property
    def playlists(self) -> list[Playlist] | None:
        parsed = [x for x in self.results if isinstance(x, Playlist)]
        return parsed

    @property
    def users(self) -> list[User] | None:
        parsed = [x for x in self.results if isinstance(x, User)]
        return parsed
