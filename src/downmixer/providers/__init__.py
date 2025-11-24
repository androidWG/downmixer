"""Defines base provider classes and give default lyrics, info and audio providers. For more information on Downmixer's providers system, refer to the [Providers](../../providers/index.md) page."""

from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path
from typing import List, Optional, Type

from downmixer import utils
from downmixer.providers.connections import Connection, NotConnectedException
from downmixer.providers.interfaces import (
    AudioProviderInterface,
    BaseProviderInterface,
    LibraryProviderInterface,
    LyricsProviderInterface,
)
from downmixer.types import LoggerLike
from downmixer.types.library import Playlist, ResourceType, Song
from downmixer.types.processing import Download
from downmixer.types.search import (
    AudioSearchResult,
    InfoSearchResult,
    InfoSearchResultList,
    LyricsSearchResult,
)


# noinspection PyUnboundLocalVariable
class LoggerWrapper:
    # TODO: make it print to stdout if no logger is provided
    @staticmethod
    def debug(msg):
        nonlocal logger
        logger.debug(msg)

    @staticmethod
    def info(msg):
        nonlocal logger
        logger.info(msg)

    @staticmethod
    def warning(msg):
        nonlocal logger
        logger.warning(msg)

    @staticmethod
    def error(msg, exc_info=None):
        nonlocal logger
        logger.error(msg, exc_info=exc_info)


class BaseProvider:
    _name: str = ""
    _pretty_name: str = ""
    _default_options: dict = {}

    _interfaces: List[BaseProviderInterface] = []

    connection: Connection = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def pretty_name(self) -> str:
        return self._pretty_name

    @property
    def available_interfaces(self) -> List[Type[BaseProviderInterface]]:
        return [i.__bases__[1].__name__ for i in self._interfaces]

    def __init__(
        self,
        connection: Connection,
        options: Optional[dict] = None,
        logger: "LoggerLike" = LoggerWrapper(),
    ):
        """Initializes the provider object. If applicable, does not authenticate to the service.

        Args:
            options: Dictionary of options to pass to the provider. See documentation for each provider for
                available options.
            logger: Logger-like object to use for logging. If None, uses the default logger.
        """
        if any(char.isspace() for char in self.name):
            raise ValueError(
                "Provider name cannot contain whitespace characters. Use the 'pretty_name' attribute for human readable names."
            )

        self.options = utils.merge_dicts_with_priority(self._default_options, options)
        self.logger = logger

        self.connection = connection
        self.connection.initialize()


class BaseAudioProvider(BaseProvider):
    """
    Base class for all audio providers. Defines the interface that any audio provider in Downmixer should use.
    """

    async def search(self, song: Song) -> list[AudioSearchResult] | Song:
        """Retrieves search results as list of `AudioSearchResult` objects ordered by match, highest to lowest.
        If no results are found, returns the Song object.

        Args:
            song (Song): Song object which will be searched.

        Returns:
            Optional list containing the search results as `AudioSearchResult` objects.
        """
        raise NotImplementedError

    async def download(
        self, result: AudioSearchResult, path: Path
    ) -> Optional[Download]:
        """Downloads, using this provider, a search result to the path specified.

        Args:
            result (AudioSearchResult): The `AudioSearchResult` that matches with this provider class.
            path (Path): The folder (not filename) in which the file will be downloaded.

        Returns:
            Download object with the downloaded file information.
        """
        raise NotImplementedError


class BaseLyricsProvider(BaseProvider):
    """
    Base class for all lyrics providers. Defines the interface that any lyrics provider in Downmixer should use.
    """

    async def search(self, song: Song) -> Optional[list[LyricsSearchResult]]:
        """Retrieves search results as list of `LyricsSearchResult` objects ordered by match, highest to lowest.
        Can return None if a problem occurs.

        Args:
            song (Song): Song object which will be searched.

        Returns:
            Optional list containing the search results as `LyricsSearchResult` objects.
        """
        raise NotImplementedError

    async def get_lyrics(self, result: LyricsSearchResult) -> Optional[str]:
        """Retrieves lyrics for a specific search result from this provider.

        Args:
            result (LyricsSearchResult): The song being searched.

        Returns:
            Optional string with the lyrics of the song.
        """
        raise NotImplementedError


# noinspection PyTypeChecker
class BaseInfoProvider(BaseProvider):
    """Base class for all song info providers. Defines the interface that any song info provider in Downmixer should
    use.

    Info providers are streaming platforms where a user has a library of songs, a.k.a. Spotify, YouTube Music,
    Deezer, Apple Music, etc. Used to get the user's library and read the data of that song on said platform.
    """

    connected = False

    def _check_connection(self):
        if not self.connected:
            raise NotConnectedException(
                "Not connected to platform, cannot retrieve data"
            )

    def check_valid_url(self, url: str, type_filter: list[ResourceType] = None) -> bool:
        pass

    def get_resource_type(self, value: str) -> ResourceType | None:
        """Determines the `ResourceType` of the library item.

        Returns:
            Instance of `ResourceType` enum.
        """
        pass

    def connect(self):
        """Connects to the info provider. Should set the `connected` attribute to True if successful."""
        pass

    def search(self, query: str) -> InfoSearchResultList:
        """Searches for a query on the info provider and returns an `InfoSearchResultList` object.

        Args:
            query: String containing the search query.
        Returns:
            InfoSearchResultList: Object containing the search results.
        """
        self._check_connection()

        pass

    def search_song(self, song: Song) -> list[InfoSearchResult]:
        """Searches for a song on the info provider and returns a list of `InfoSearchResult` objects ordered by match,
        highest to lowest.

        Args:
            song: Song object which will be searched.
        Returns:
            list[InfoSearchResult]: List containing the search results as `InfoSearchResult` objects.
        """
        self._check_connection()

        pass

    def get_song(self, track_id: str) -> Song:
        """Retrieve a song from the info provider. Returns a new Song object with the metadata from
        the provider.

        Args:
            track_id (str): A string containing a valid ID for the provider.

        Returns:
            Song object with the metadata retrieved from the provider.
        """
        self._check_connection()

        if not self.check_valid_url(track_id, [ResourceType.SONG]):
            raise ValueError(f"{track_id} is an invalid song URL or ID")

        pass

    def get_all_playlist_songs(self, playlist_id: str) -> list[Song]:
        """Retrieves the all the songs from a playlist as a list.
        Args:
            playlist_id (str): A string containing a valid ID for the provider.

        Returns:
            User's playlists as a list of Song objects.
        """
        self._check_connection()

        if not self.check_valid_url(
            playlist_id, [ResourceType.PLAYLIST, ResourceType.ALBUM]
        ):
            raise ValueError(f"{playlist_id} is an invalid playlist URL or ID")

        pass

    def get_all_user_playlists(self) -> list[Playlist]:
        """Retrieves the all the user's playlists in a list.

        Returns:
            User's playlists as a list of Playlist objects.
        """
        self._check_connection()
        pass

    def get_all_user_albums(self) -> list[Playlist]:
        """Retrieves the all the user's saved albums in a list.

        Returns:
            User's albums as a list of Album objects.
        """
        self._check_connection()
        pass

    def get_all_user_songs(self) -> list[Song]:
        """Retrieves the all the user's liked/saved songs in a list (for example, on Spotify, should return user's
        saved tracks).

        Returns:
            User's playlists as a list of Playlist objects.
        """
        self._check_connection()
        pass


# TODO: Add support for importing third-party providers
def _import_submodules(prefix: str):
    providers_path = str(Path(__file__).parent.joinpath(prefix).absolute())
    current_package_name = sys.modules[__name__].__name__

    for loader, name, is_pkg in pkgutil.walk_packages([providers_path]):
        importlib.import_module(f"{current_package_name}.{prefix}.{name}")


def get_all_audio_providers() -> list[Type[BaseAudioProvider]]:
    """Imports providers from internal submodules folder and returns a list containing all subclasses of
    BaseAudioProvider."""
    _import_submodules("audio")
    return BaseAudioProvider.__subclasses__()


def get_all_lyrics_providers() -> list[Type[BaseLyricsProvider]]:
    """Imports providers from internal submodules folder and returns a list containing all subclasses of
    BaseLyricsProvider."""
    _import_submodules("lyrics")
    return BaseLyricsProvider.__subclasses__()


def get_all_info_providers() -> list[Type[BaseInfoProvider]]:
    """Imports providers from internal submodules folder and returns a list containing all subclasses of
    BaseInfoProvider."""
    _import_submodules("info")
    return BaseInfoProvider.__subclasses__()
