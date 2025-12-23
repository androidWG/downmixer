from __future__ import annotations

import importlib
import re
from typing import Optional

import spotipy

from downmixer.providers import (
    BaseProvider,
)
from downmixer.providers.connections import AuthenticatedConnection
from downmixer.types import LoggerLike
from downmixer.types.library import ResourceType
from downmixer.utils.logging import ConsoleLogger

RESOURCE_TYPE_MAP = {
    ResourceType.SONG: "track",
    ResourceType.ALBUM: "album",
    ResourceType.PLAYLIST: "playlist",
    ResourceType.ARTIST: "artist",
}


class SpotifyConnection(AuthenticatedConnection):
    """Spotify connection class."""

    _default_options = {
        "auth_manager_class": "SpotifyOAuth",
        "auth_manager_options": {
            "scope": "user-library-read,user-follow-read,playlist-read-private,playlist-read-collaborative"
        },
    }

    _client: spotipy.Spotify = None

    auth_manager: (
        spotipy.SpotifyOAuth
        | spotipy.SpotifyClientCredentials
        | spotipy.SpotifyImplicitGrant
    )

    def initialize(self):
        module = importlib.import_module("spotipy")
        auth_class = getattr(module, self.options["auth_manager_class"])

        self.logger.debug(f"Initializing auth class {auth_class.__name__}")
        try:
            self.auth_manager = auth_class(**self.options["auth_manager_options"])
            self._initialized = True
            return True
        except Exception as e:
            # TODO: catch specific exceptions
            self.logger.error("Error while creating spotipy auth manager: %s", e)
            raise e

    def authenticate(self, **kwargs) -> bool:
        self.logger.debug(f"Initializing Spotify client")

        try:
            self._client = spotipy.Spotify(auth_manager=self.auth_manager, **kwargs)
            self._authenticated = True
            return True
        except Exception as e:
            # TODO: catch specific exceptions
            self.logger.error("Failed to initialize Spotify client: %s", e)
            raise e

    def check_valid_url(self, url: str, type_filter: list[ResourceType] = None) -> bool:
        """Check if a URL is a valid Spotify resource URL for the given types.

        Args:
            url (str): The URL to check.
            type_filter (list[ResourceType], optional): List of resource types to check against. Defaults to all types.

        Returns:
            bool: True if the URL is valid for the given types, False otherwise.
        """
        if type_filter is None:
            type_filter = [e for e in ResourceType]

        for t in type_filter:
            regex = r"spotify.*" + RESOURCE_TYPE_MAP[t] + r"(?::|\/)(\w{20,24})"
            if re.search(regex, url) is not None:
                return True

        return False

    def get_resource_type(self, value: str) -> ResourceType | None:
        return super().get_resource_type(value)


class SpotifyProvider(BaseProvider):
    """Spotify provider class."""

    _name = "spotify"
    _pretty_name = "Spotify"

    def __init__(
        self,
        connection: SpotifyConnection,
        options: Optional[dict] = None,
        logger: "LoggerLike" = ConsoleLogger(),
    ):
        assert isinstance(
            connection, SpotifyConnection
        ), "SpotifyProvider requires a SpotifyConnection instance."

        super().__init__(connection, options, logger)

        from downmixer.providers.spotify.interfaces import (
            SpotifyLibraryProvider,
            SpotifyMetadataProvider,
        )

        self._interfaces = [
            SpotifyMetadataProvider(connection, self.name),
            SpotifyLibraryProvider(connection, self.name),
        ]
