from typing import List

from ytmusicapi import YTMusic

from downmixer.providers import LibraryProviderInterface
from downmixer.providers.interfaces import MetadataProviderInterface
from downmixer.providers.yt_music.library import (
    YTMusicAlbum,
    YTMusicArtist,
    YTMusicPlaylist,
    YTMusicSong,
)
from downmixer.types.library import Album, Artist, Playlist, ResourceType, Song, User
from downmixer.types.search import SearchResult


class YTMusicMetadataProvider(MetadataProviderInterface):
    client: YTMusic

    async def fetch_album(self, id: str) -> Album:
        pass

    async def fetch_artist(self, id: str) -> Artist:
        pass

    async def fetch_list_songs(self, id: str) -> list[Song]:
        pass

    async def fetch_playlist(self, id: str) -> Playlist:
        result = self.client.get_playlist(id, limit=None)
        return YTMusicPlaylist.from_provider(result)

    async def fetch_song(self, id: str) -> Song:
        result = self.client.get_song(id)
        return YTMusicSong.from_provider(result)

    async def fetch_user(self, id: str) -> User:
        pass

    async def search(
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


class YTMusicLibraryProvider(LibraryProviderInterface):
    async def fetch_user_albums(self) -> list[Album]:
        pass

    async def fetch_user_artists(self) -> list[Artist]:
        pass

    async def fetch_user_playlists(self) -> list[Playlist]:
        pass

    async def fetch_user_songs(self) -> list[Song]:
        pass
