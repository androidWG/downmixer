import re
from typing import Callable, List, Optional

from ytmusicapi import YTMusic
from ytmusicapi.exceptions import YTMusicServerError, YTMusicUserError

from downmixer.providers import BaseProvider, Connection
from downmixer.providers.interfaces import (
    LibraryProviderInterface,
    MetadataProviderInterface,
)
from downmixer.providers.yt_music.library import *
from downmixer.types.library import *
from downmixer.types.search import SearchResult
from downmixer.utils.logging import ConsoleLogger

ALBUM_MARKER = "MPRE"

YOUTUBE_URL_REGEX = r"/^(?:(?:https|http):\/\/)?(?:www\.)?(?:youtu\.be\/|youtube\.com\/(?:embed\/|v\/|watch\?v=|watch\?.+&v=))([\w-]{11})(?:\S+)?$/"


class YTMusicBasicConnection(Connection):
    client: YTMusic

    def check_valid_url(self, url: str, type_filter: list[ResourceType] = None) -> bool:
        match = re.match(YOUTUBE_URL_REGEX, url)
        return bool(match)

    def get_resource_type(self, value: str) -> ResourceType | None:
        if value.startswith("MPRE"):
            return ResourceType.ALBUM

        test_methods: list[tuple[ResourceType, Callable]] = [
            (ResourceType.SONG, self.client.get_song),
            (ResourceType.ALBUM, self.client.get_album_browse_id),
            (ResourceType.PLAYLIST, self.client.get_playlist),
            (ResourceType.ARTIST, self.client.get_artist),
            (ResourceType.USER, self.client.get_user),
        ]

        for t in test_methods:
            try:
                result = t[1](value)
                if result is None:
                    continue
                elif isinstance(result, str) and result.startswith("MPRE"):
                    continue
                elif result.get("playabilityStatus", {}).get("status") == "ERROR":
                    continue
                else:
                    return t[0]
            except (ValueError, KeyError, YTMusicUserError, YTMusicServerError) as e:
                self.logger.debug(f"Error while checking URL {e}")
                continue

        return None

    def initialize(self) -> bool:
        # For some reason some songs like 70tjloUDVlGYkapPPTWRxU weren't found via ISRC if the language param was not
        # specified 🤷🏻‍♀️. Selecting English bought a completely fucked up result too. I copied "de" (aka German)
        # from spotDL
        self._client = YTMusic(language="de")
        self._initialized = True

        return self._initialized


class YTMusicProvider(
    BaseProvider, MetadataProviderInterface, LibraryProviderInterface
):
    """YouTube Music provider class."""

    _name = "yt_music"
    _pretty_name = "YouTube Music"

    client: YTMusic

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

    def _get_browse_id(self, id: str) -> str | None:
        if not id.startswith(ALBUM_MARKER):
            browse_id = self.client.get_album_browse_id(id)
        else:
            browse_id = id
        return browse_id

    def fetch_album(self, id: str) -> Album:
        browse_id = self._get_browse_id(id)
        result = self.client.get_album(browse_id)
        return YTMusicAlbum.from_provider(result)

    def fetch_artist(self, id: str) -> Artist:
        pass

    def fetch_list_songs(self, id: str) -> list[Song]:
        resource_type = self.connection.get_resource_type(id)
        if resource_type == ResourceType.PLAYLIST:
            results = self.client.get_playlist(id, limit=None)
            return YTMusicSong.from_provider_list(results["tracks"])
        elif resource_type == ResourceType.ALBUM:
            browse_id = self._get_browse_id(id)

            results = self.client.get_album(browse_id)
            return YTMusicSong.from_provider_list(
                results["tracks"],
                extra_data={"album": results, "album_browse_id": browse_id},
            )

        raise ValueError(f"ID {id} is not a valid playlist or album URL/URI.")

    def fetch_playlist(self, id: str) -> Playlist:
        result = self.client.get_playlist(id, limit=None)
        return YTMusicPlaylist.from_provider(result)

    def fetch_song(self, id: str) -> Song:
        result = self.client.get_song(id)
        return YTMusicSong.from_provider(result)

    def fetch_user(self, id: str) -> User:
        pass

    def search(
        self, query: str, accepted_types: list[ResourceType] = None
    ) -> List[SearchResult]:
        # ignoring accepted_types since YTMusic search doesn't support filtering uploads
        parsed_results: list[SearchResult] = []
        results = self.client.search(query)
        for r in results:
            if (
                r["resultType"] == "song"
                or r["resultType"] == "video"
                and r["videoType"] == "MUSIC_VIDEO_TYPE_OMV"
            ):
                parsed_results.append(
                    SearchResult(self.name, YTMusicSong.from_provider(r))
                )
            elif r["resultType"] == "album":
                parsed_results.append(
                    SearchResult(self.name, YTMusicAlbum.from_provider(r))
                )
            elif r["resultType"] == "artist":
                parsed_results.append(
                    SearchResult(self.name, YTMusicArtist.from_provider(r))
                )
            elif r["resultType"] == "playlist":
                parsed_results.append(
                    SearchResult(self.name, YTMusicPlaylist.from_provider(r))
                )

        return parsed_results

    def fetch_user_albums(self) -> list[Album]:
        pass

    def fetch_user_artists(self) -> list[Artist]:
        pass

    def fetch_user_playlists(self) -> list[Playlist]:
        pass

    def fetch_user_songs(self) -> list[Song]:
        pass
