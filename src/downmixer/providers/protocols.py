from __future__ import annotations

from abc import abstractmethod
from pathlib import Path
from typing import List, Optional, Protocol, runtime_checkable

from downmixer.types.library import Album, Artist, Playlist, ResourceType, Song, User
from downmixer.types.processing import LocalFile
from downmixer.types.search import SearchResult


class UnsupportedException(BaseException):
    pass


class IncompleteSupportWarning(Warning):
    pass


@runtime_checkable
class SupportsMetadata(Protocol):
    def search(
        self, query: str, accepted_types: list[ResourceType] = None
    ) -> List[SearchResult]:
        raise NotImplementedError

    @abstractmethod
    def fetch_song(self, id: str) -> Song:
        raise NotImplementedError

    @abstractmethod
    def fetch_album(self, id: str) -> Album:
        raise NotImplementedError

    @abstractmethod
    def fetch_artist(self, id: str) -> Artist:
        raise NotImplementedError

    @abstractmethod
    def fetch_playlist(self, id: str) -> Playlist:
        raise NotImplementedError

    @abstractmethod
    def fetch_user(self, id: str) -> User:
        raise NotImplementedError

    @abstractmethod
    def fetch_list_songs(self, id: str) -> list[Song]:
        """Retrieves the all the songs from a playlist or album as a list.
        Args:
            id (str): A string containing a valid ID for the provider.

        Returns:
            All songs in the object.
        """
        raise NotImplementedError


@runtime_checkable
class SupportsAudioDownload(Protocol):
    @abstractmethod
    def is_downloadable(self, song: Song) -> bool:
        raise NotImplementedError

    @abstractmethod
    def fetch_audio(
        self, song: SearchResult[Song] | str, path: Path
    ) -> Optional[LocalFile]:
        """Downloads, using this provider, a search result to the path specified.

        Args:
                path:
                song:
        result (AudioSearchResult): The `AudioSearchResult` that matches with this provider class.
        path (Path): The folder (not filename) in which the file will be downloaded.

        Returns:
        Download object with the downloaded file information.
        """
        raise NotImplementedError


@runtime_checkable
class SupportsLibrary(Protocol):
    @abstractmethod
    def fetch_user_playlists(self) -> list[Playlist]:
        """Retrieves the all the user's playlists in a list.

        Returns:
            User's playlists as a list of Playlist objects.
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_user_albums(self) -> list[Album]:
        """Retrieves the all the user's saved albums in a list.

        Returns:
            User's albums as a list of Album objects.
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_user_songs(self) -> list[Song]:
        """Retrieves the all the user's liked/saved songs in a list (for example, on Spotify, should return user's
        saved tracks).

        Returns:
            User's playlists as a list of Playlist objects.
        """
        raise NotImplementedError

    @abstractmethod
    def fetch_user_artists(self) -> list[Artist]:
        """Retrieves the all the user's followed artists in a list.

        Returns:
            User's followed artists as a list of artist names.
        """
        raise NotImplementedError


@runtime_checkable
class SupportsLyrics(Protocol):
    @abstractmethod
    def fetch_lyrics(self, song: Song | str) -> str:
        """Fetch lyrics for a given song and artist."""
        raise NotImplementedError

    @abstractmethod
    def list_supported_languages(self):
        """List all supported languages for lyrics."""
        raise NotImplementedError
