"""Defines base provider classes and give default lyrics, info and audio providers. For more information on Downmixer's providers system, refer to the [Providers](../../providers/index.md) page."""

from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path
from typing import Optional, Type
from warnings import deprecated

from downmixer import utils
from downmixer.providers.connections import Connection, NotConnectedException
from downmixer.providers.interfaces import (
    AudioProviderInterface,
    BaseProviderInterface,
    LibraryProviderInterface,
    LyricsProviderInterface,
)
from downmixer.types.exceptions import NotInitializedError
from downmixer.types import LoggerLike
from downmixer.types.library import Song
from downmixer.types.processing import Download
from downmixer.types.search import (
    AudioSearchResult,
    LyricsSearchResult,
)
from downmixer.utils.logging import ConsoleLogger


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
    def available_interfaces(self) -> list[type]:
        return [i.__class__.__bases__[0] for i in self._interfaces]

    def get_interface(self, interface: BaseProviderInterface):
        try:
            return [x for x in self._interfaces if isinstance(x, interface)][0]
        except KeyError:
            return None

    def __init__(
        self,
        connection: Connection,
        options: Optional[dict] = None,
        logger: "LoggerLike" = ConsoleLogger(),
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
        if not self.connection.ready:
            NotInitializedError()


@deprecated("Use BaseProvider and interfaces instead")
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


@deprecated("Use BaseProvider and interfaces instead")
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


# TODO: Add support for importing third-party providers
def _import_submodules(prefix: str):
    providers_path = str(Path(__file__).parent.joinpath(prefix).absolute())
    current_package_name = sys.modules[__name__].__name__

    for loader, name, is_pkg in pkgutil.walk_packages([providers_path]):
        importlib.import_module(f"{current_package_name}.{prefix}.{name}")


@deprecated("Use BaseProvider and interfaces instead")
def get_all_audio_providers() -> list[Type[BaseAudioProvider]]:
    """Imports providers from internal submodules folder and returns a list containing all subclasses of
    BaseAudioProvider."""
    _import_submodules("audio")
    return BaseAudioProvider.__subclasses__()


@deprecated("Use BaseProvider and interfaces instead")
def get_all_lyrics_providers() -> list[Type[BaseLyricsProvider]]:
    """Imports providers from internal submodules folder and returns a list containing all subclasses of
    BaseLyricsProvider."""
    _import_submodules("lyrics")
    return BaseLyricsProvider.__subclasses__()
