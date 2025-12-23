from typing import Optional

from ytmusicapi import YTMusic

from downmixer.providers import BaseProvider, Connection
from downmixer.types.library import ResourceType
from downmixer.utils.logging import ConsoleLogger


class YTMusicBasicConnection(Connection):
    _client: YTMusic = None

    def check_valid_url(self, url: str, type_filter: list[ResourceType] = None) -> bool:
        pass

    def get_resource_type(self, value: str) -> ResourceType | None:
        pass

    def initialize(self) -> bool:
        # For some reason some songs like 70tjloUDVlGYkapPPTWRxU weren't found via ISRC if the language param was not
        # specified 🤷🏻‍♀️. Selecting English bought a completely fucked up result too. I copied "de" (aka German)
        # from spotDL
        self._client = YTMusic(language="de")
        self._initialized = True


class YTMusicProvider(BaseProvider):
    """YouTube Music provider class."""

    _name = "yt_music"
    _pretty_name = "YouTube Music"

    def __init__(
        self,
        connection: YTMusicBasicConnection,
        options: Optional[dict] = None,
        logger: "LoggerLike" = ConsoleLogger(),
    ):
        assert isinstance(
            connection, YTMusicBasicConnection
        ), "YTMusicProvider requires a YTMusicBasicConnection instance."

        super().__init__(connection, options, logger)

        from downmixer.providers.yt_music.interfaces import (
            YTMusicLibraryProvider,
            YTMusicMetadataProvider,
        )

        self._interfaces = [
            YTMusicMetadataProvider(connection, self.name),
            YTMusicLibraryProvider(connection, self.name),
        ]
