from pathlib import Path
from typing import List, Optional

from downmixer.providers import AudioProviderInterface, BaseProvider
from downmixer.providers.connections import AuthenticatedConnection
from downmixer.providers.interfaces import MetadataProviderInterface
from downmixer.providers.qobuz import bundle
from downmixer.providers.qobuz.client import QobuzClient
from downmixer.providers.qobuz.library import (
    QobuzAlbum,
    QobuzArtist,
    QobuzPlaylist,
    QobuzSong,
)
from downmixer.types.library import Album, Artist, Playlist, ResourceType, Song, User
from downmixer.types.processing import LocalFile
from downmixer.types.search import SearchResult

RESOURCE_TYPE_MAP = {
    ResourceType.SONG: "track",
    ResourceType.ALBUM: "album",
    ResourceType.PLAYLIST: "playlist",
    ResourceType.ARTIST: "artist",
}


class QobuzConnection(AuthenticatedConnection):
    _client: QobuzClient = None

    def check_valid_url(self, url: str, type_filter: list[ResourceType] = None) -> bool:
        pass

    def get_resource_type(self, value: str) -> ResourceType | None:
        pass

    def initialize(self) -> bool:
        qobuz_bundle = bundle.Bundle()
        self._client = QobuzClient(qobuz_bundle, self.logger)

        self._initialized = True
        return True

    def authenticate(self, **kwargs) -> bool:
        password = self.options["password"].encode("utf-8")

        success = self._client.login(self.options["email"], password)
        self._authenticated = success
        return success


class QobuzProvider(BaseProvider, MetadataProviderInterface, AudioProviderInterface):
    _name = "qobuz"
    _pretty_name = "Qobuz"

    _default_options = {
        "quality": 6,
        "email": None,
        "password": None,
        "downgrade_quality": False,
    }

    client: QobuzClient

    def fetch_album(self, id: str) -> Album:
        pass

    def fetch_artist(self, id: str) -> Artist:
        pass

    def fetch_list_songs(self, id: str) -> list[Song]:
        pass

    def fetch_playlist(self, id: str) -> Playlist:
        pass

    def fetch_song(self, id: str) -> Song:
        pass

    def fetch_user(self, id: str) -> User:
        pass

    def search(
        self, query: str, accepted_types: list[ResourceType] = None
    ) -> List[SearchResult]:
        if accepted_types is None:
            accepted_types = [ResourceType.SONG]
        elif accepted_types == [ResourceType.USER]:
            raise ValueError("User searches not supported for Qobuz")

        results = {}
        for t in accepted_types:
            t_ = RESOURCE_TYPE_MAP[t]
            endpoint = f"{t_}/search"
            result = self.client.request(endpoint, query=query, limit=20, offset=0)

            results[t] = result[t_.lower() + "s"]["items"]

        parsed_results: list[SearchResult] = []
        if results.get(ResourceType.SONG, None):
            parsed_results += [
                SearchResult(self.name, QobuzSong.from_provider(i))
                for i in results[ResourceType.SONG]
            ]
        if results.get(ResourceType.ALBUM, None):
            parsed_results += [
                SearchResult(self.name, QobuzAlbum.from_provider(i))
                for i in results[ResourceType.ALBUM]
            ]
        if results.get(ResourceType.PLAYLIST, None):
            parsed_results += [
                SearchResult(self.name, QobuzPlaylist.from_provider(i))
                for i in results[ResourceType.PLAYLIST]
            ]
        if results.get(ResourceType.ARTIST, None):
            parsed_results += [
                SearchResult(self.name, QobuzArtist.from_provider(i))
                for i in results[ResourceType.ARTIST]
            ]

        return parsed_results

    def fetch_audio(
        self, song: SearchResult[Song] | str, path: Path
    ) -> Optional[LocalFile]:
        song_id = song.id
        parse = self._get_track_url(song_id, self.options["quality"])

        if "sample" in parse or not parse["sampling_rate"]:
            self.logger.info(f"Demo. Skipping")
            return None

        quality_met = self._is_quality_met(parse)

        if not self.options["downgrade_quality"] and not quality_met:
            self.logger.info(
                f"Skipping {song.title} as it doesn't meet quality requirement."
            )
            return None

        is_mp3 = True if int(self.options["quality"]) == 5 else False
        extension = ".mp3" if is_mp3 else ".flac"

        try:
            url = parse["url"]
        except KeyError:
            self.logger.warning(f"Track not available for download")
            return None

        filename: Path = path.joinpath(str(song.id) + extension)

        _download(filename, url)
        self.logger.info(f"Completed")

        bitrate = (parse["bit_depth"] * (parse["sampling_rate"] * 1000) * 2) / 1000

        return LocalFile(
            source=song.result,
            original=song.source,
            path=filename,
            bitrate=bitrate,
            size=path.stat().st_size,
            audio_codec=AudioCodecs(extension[1:]),
        )

    def is_downloadable(self, song: Song) -> bool:
        pass
