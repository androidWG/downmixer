"""Spotify info provider using `spotipy`"""

from __future__ import annotations

import logging
import re
from typing import Any, Callable, Optional

import spotipy

from downmixer import utils
from downmixer.matching import match
from downmixer.providers import BaseInfoProvider
from downmixer.types.library import ResourceType, Song
from downmixer.types.search import InfoSearchResult, InfoSearchResultList
from .library import SpotifyAlbum, SpotifyArtist, SpotifyPlaylist, SpotifySong

_logger = logging.getLogger("downmixer").getChild(__name__)


resource_type_map = {
    ResourceType.SONG: "track",
    ResourceType.ALBUM: "album",
    ResourceType.PLAYLIST: "playlist",
    ResourceType.ARTIST: "artist",
}


def _get_all(func: Callable, limit: int = 50, *args, **kwargs) -> list[Any]:
    """Helpers function to get all items from a paginated Spotify API endpoint.

    Args:
        func: The function mapping to an API endpoint to get the items. This function must accept `limit` and `offset` parameters.
        limit: Item limit per request. Defaults to 50, which is the maximum for most endpoints.
        *args: Args to pass to the function.
        **kwargs: Keyword args to pass to the function.

    Returns:
        list[Any]: List of all items returned by the endpoint.
    """
    counter = 0
    next_url = ""
    items = []

    while next_url is not None:
        results = func(*args, **kwargs, limit=limit, offset=limit * counter)
        next_url = results["next"]
        counter += 1
        items += results["items"]

    return items


class SpotifyInfoProvider(BaseInfoProvider):
    """
    Spotify information provider using the Spotipy API.

    This class allows retrieving information about songs, albums, playlists, and artists from Spotify.
    It handles authentication via different methods supported by Spotipy.
    """

    _name = "Spotify"

    def __init__(
        self,
        options: Optional[dict] = None,
        auth_class: (
            spotipy.SpotifyOAuth
            | spotipy.SpotifyClientCredentials
            | spotipy.SpotifyImplicitGrant
        ) = spotipy.SpotifyOAuth,
        auth_options: Optional[dict] = None,
        logger: "LoggerLike" = None,
    ):
        """Initializes the SpotifyInfoProvider and the Spotipy client. This will prompt the user to authenticate if necessary.

        Args:
            options: dict of options to directly pass to the spotipy client. See the [spotipy documentation](https://spotipy.readthedocs.io/en/latest/#spotipy.client.Spotify.__init__) for all available options.
            auth_class: The authentication class to use. Defaults to `spotipy.SpotifyOAuth`. Other options are `spotipy.SpotifyClientCredentials` and `spotipy.SpotifyImplicitGrant`. This variable is passed directly to the spotipy client with the `auth_manager` parameter. See [here](https://spotipy.readthedocs.io/en/latest/#authorization-code-flow) for more information.
            auth_options: dict of options to pass to the authentication class. See the respective spotipy documentation for all available options: [SpotifyOAuth](https://spotipy.readthedocs.io/en/latest/#spotipy.oauth2.SpotifyOAuth), [SpotifyClientCredentials](https://spotipy.readthedocs.io/en/latest/#spotipy.oauth2.SpotifyClientCredentials), [SpotifyImplicitGrant](https://spotipy.readthedocs.io/en/latest/#spotipy.oauth2.SpotifyImplicitGrant).
        """
        if not logger:
            logger = _logger

        super().__init__(options, logger)
        default_auth_options = {
            "scope": "user-library-read,user-follow-read,playlist-read-private,playlist-read-collaborative"
        }
        merged_auth_options = utils.merge_dicts_with_priority(
            default_auth_options, auth_options
        )

        self.logger.debug(f"Initializing auth class {auth_class.__name__}")
        auth_manager = auth_class(**merged_auth_options)

        try:
            parsed_options = options if options is not None else {}
            self.client = spotipy.Spotify(auth_manager=auth_manager, **parsed_options)
        except Exception as e:
            # TODO: catch specific exceptions
            self.logger.error("Failed to initialize Spotify client: %s", e)
            raise e

        self.connected = True

    def search_song(self, song: Song) -> list[InfoSearchResult]:
        super().search_song(song)

        if song.isrc:
            query = f"isrc:{song.isrc}"
        else:
            query = f"track:{song.name} artist:{song.artists[0].name}{' album:' + song.album.name if song.album else ''}"

        results = self.client.search(q=query, type="track", limit=50)
        return sorted(
            [
                InfoSearchResult(
                    provider=self.name,
                    original=song,
                    result=SpotifySong.from_provider(item),
                    match=match(song, SpotifySong.from_provider(item)),
                )
                for item in results["tracks"]["items"]
            ],
            key=lambda x: x.match.sum,
            reverse=True,
        )

    def search(
        self,
        query: str,
        resource_types: list[ResourceType] = None,
    ) -> InfoSearchResultList:
        super().search(query)

        if resource_types is None:
            resource_types = [ResourceType.SONG]

        types = []
        for r in resource_types:
            match r:
                case ResourceType.SONG:
                    types.append("track")
                case ResourceType.ALBUM:
                    types.append("album")
                case ResourceType.PLAYLIST:
                    types.append("playlist")
                case ResourceType.ARTIST:
                    types.append("artist")
                case _:
                    self.logger.debug(
                        f"Unsupported resource type {r} for search, skipping"
                    )

        results = self.client.search(q=query, type=",".join(types), limit=50)
        parsed_results = []
        if results.get("tracks", None):
            parsed_results.append(
                *[SpotifySong.from_provider(i) for i in results["tracks"]["items"]]
            )
        if results.get("albums", None):
            parsed_results.append(
                *[SpotifyAlbum.from_provider(i) for i in results["tracks"]["items"]]
            )
        if results.get("playlists", None):
            parsed_results.append(
                *[SpotifyPlaylist.from_provider(i) for i in results["tracks"]["items"]]
            )
        if results.get("artists", None):
            parsed_results.append(
                *[SpotifyArtist.from_provider(i) for i in results["tracks"]["items"]]
            )

        return InfoSearchResultList(provider=self.name, results=parsed_results)

    def get_resource_type(self, value: str) -> ResourceType | None:
        """Get the resource type from a Spotify URL or URI.

        Args:
            value (str): The Spotify URL or URI.

        Returns:
            ResourceType | None: The detected resource type, or None if not found.
        """
        if not self.check_valid_url(value):
            return None

        pattern = r"spotify(?:.com)?(?::|\/)(\w*)(?::|\/)(?:\w{20,24})"
        matches = re.search(pattern, value)

        if matches is None:
            return None
        else:
            return list(resource_type_map.keys())[
                list(resource_type_map.values()).index(matches.group(1).lower())
            ]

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
            regex = r"spotify.*" + resource_type_map[t] + r"(?::|\/)(\w{20,24})"
            if re.search(regex, url) is not None:
                return True

        return False

    def get_song(self, track_id: str) -> SpotifySong:
        """Retrieve a song from Spotify by its track ID.

        Args:
            track_id (str): The Spotify track ID or URI.

        Returns:
            SpotifySong: The song object corresponding to the track ID.
        """
        super().get_song(track_id)

        result = self.client.track(track_id)
        return SpotifySong.from_provider(result)

    def get_all_playlist_songs(self, playlist_id: str) -> list[SpotifySong]:
        """Retrieve all songs from a Spotify playlist or album.

        Args:
            playlist_id (str): The Spotify playlist or album ID or URI.

        Returns:
            list[SpotifySong]: List of all songs in the playlist or album.
        """
        super().get_all_playlist_songs(playlist_id)

        if self.check_valid_url(playlist_id, [ResourceType.PLAYLIST]):
            results = _get_all(
                self.client.playlist_items, limit=50, playlist_id=playlist_id
            )
            return SpotifySong.from_provider_list(results)
        else:
            album_info = self.client.album(playlist_id)
            results = _get_all(self.client.album_tracks, limit=50, album_id=playlist_id)
            return SpotifySong.from_provider_list(
                results, extra_data={"album": album_info}
            )

    def get_all_user_playlists(self) -> list[SpotifyPlaylist]:
        """Retrieve all playlists for the current Spotify user.

        Returns:
            list[SpotifyPlaylist]: List of all user playlists.
        """
        super().get_all_user_playlists()

        results = _get_all(self.client.current_user_playlists)
        return SpotifyPlaylist.from_provider_list(results)

    def get_all_user_albums(self) -> list[SpotifyAlbum]:
        """Retrieve all saved albums for the current Spotify user.

        Returns:
            list[SpotifyAlbum]: List of all user albums.
        """
        super().get_all_user_albums()

        results = _get_all(self.client.current_user_saved_albums, limit=50)
        return SpotifyAlbum.from_provider_list(results)

    def get_all_user_songs(self) -> list[SpotifySong]:
        """Retrieve all saved songs for the current Spotify user.

        Returns:
            list[SpotifySong]: List of all user saved songs.
        """
        super().get_all_user_songs()

        results = _get_all(self.client.current_user_saved_tracks, limit=50)
        return SpotifySong.from_provider_list(results)
