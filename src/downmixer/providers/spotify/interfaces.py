from __future__ import annotations

from typing import Any, Callable, List

import spotipy

from downmixer.providers import LibraryProviderInterface
from downmixer.providers.interfaces import MetadataProviderInterface
from downmixer.providers.spotify.library import (
    SpotifyAlbum,
    SpotifyArtist,
    SpotifyPlaylist,
    SpotifySong,
    SpotifyUser,
)
from downmixer.types.library import Album, Artist, Playlist, ResourceType, Song, User
from downmixer.types.search import SearchResult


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


class SpotifyMetadataProvider(MetadataProviderInterface):
    client: spotipy.Spotify

    async def fetch_list_songs(self, id: str) -> list[Song]:
        if self.connection.check_valid_url(id, [ResourceType.PLAYLIST]):
            results = _get_all(self.client.playlist_items, limit=50, playlist_id=id)

            return SpotifySong.from_provider_list(results)
        elif self.connection.check_valid_url(id, [ResourceType.ALBUM]):
            album_info = self.client.album(id)
            results = _get_all(self.client.album_tracks, limit=50, album_id=id)

            return SpotifySong.from_provider_list(
                results, extra_data={"album": album_info}
            )

        raise ValueError(f"ID {id} is not a valid playlist or album URL/URI.")

    async def fetch_album(self, id: str) -> Album:
        result = self.client.album(id)
        return SpotifyAlbum.from_provider(result)

    async def fetch_artist(self, id: str) -> Artist:
        result = self.client.artist(id)
        return SpotifyArtist.from_provider(result)

    async def fetch_playlist(self, id: str) -> Playlist:
        result = self.client.playlist(id)
        return SpotifyPlaylist.from_provider(result)

    async def fetch_song(self, id: str) -> Song:
        result = self.client.track(id)
        return SpotifySong.from_provider(result)

    async def fetch_user(self, id: str) -> User:
        result = self.client.user(id)
        return SpotifyUser.from_provider(result)

    async def search(
        self, query: str, accepted_types: list[ResourceType] = None
    ) -> list[SearchResult]:
        await super().search(query)

        if accepted_types is None:
            accepted_types = [ResourceType.SONG]

        types = []
        for r in accepted_types:
            if r == ResourceType.SONG:
                types.append("track")
            elif r == ResourceType.ALBUM:
                types.append("album")
            elif r == ResourceType.PLAYLIST:
                types.append("playlist")
            elif r == ResourceType.ARTIST:
                types.append("artist")

        results = self.client.search(q=query, type=",".join(types), limit=50)
        parsed_results: list[SearchResult] = []
        if results.get("tracks", None):
            parsed_results.append(
                *[
                    SearchResult(self.name, SpotifySong.from_provider(i))
                    for i in results["tracks"]["items"]
                ]
            )
        if results.get("albums", None):
            parsed_results.append(
                *[
                    SearchResult(self.name, SpotifyAlbum.from_provider(i))
                    for i in results["albums"]["items"]
                ]
            )
        if results.get("playlists", None):
            parsed_results.append(
                *[
                    SearchResult(self.name, SpotifyPlaylist.from_provider(i))
                    for i in results["playlists"]["items"]
                ]
            )
        if results.get("artists", None):
            parsed_results.append(
                *[
                    SearchResult(self.name, SpotifyArtist.from_provider(i))
                    for i in results["artists"]["items"]
                ]
            )

        return parsed_results


class SpotifyLibraryProvider(LibraryProviderInterface):
    client: spotipy.Spotify

    async def fetch_user_albums(self) -> list[Album]:
        results = _get_all(self.client.current_user_saved_albums, limit=50)
        return SpotifyAlbum.from_provider_list(results)

    async def fetch_user_artists(self) -> list[Artist]:
        results = _get_all(self.client.current_user_followed_artists, limit=50)
        return SpotifyArtist.from_provider_list(results)

    async def fetch_user_playlists(self) -> list[Playlist]:
        results = _get_all(self.client.current_user_playlists)
        return SpotifyPlaylist.from_provider_list(results)

    async def fetch_user_songs(self) -> list[Song]:
        results = _get_all(self.client.current_user_saved_tracks, limit=50)
        return SpotifySong.from_provider_list(results)
