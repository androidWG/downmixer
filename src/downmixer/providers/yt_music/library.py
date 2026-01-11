from typing import Any

from downmixer.types.library import Album, Artist, Playlist, Song, User

__all__ = [
    "YTMusicUser",
    "YTMusicArtist",
    "YTMusicSong",
    "YTMusicAlbum",
    "YTMusicPlaylist",
]


class YTMusicArtist(Artist):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return Artist(name=data["artist"], id=data["browseId"])


class YTMusicAlbum(Album):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        if data.get("browseId"):
            id = data["browseId"]
        else:
            id = extra_data["album_browse_id"]

        return Album(
            name=data["title"],
            id=id,
            date=data.get("year"),
            artists=(
                [Artist(name=a["name"], id=a["id"]) for a in data["artists"]]
                if data.get("artists") and len(data["artists"]) > 0
                else None
            ),
        )


class YTMusicSong(Song):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        extracted_album = data.get("album")
        if type(extracted_album) is dict:
            album = Album(name=extracted_album["name"], id=extracted_album["id"])
        elif extra_data and "album" in extra_data.keys():
            album = YTMusicAlbum.from_provider(extra_data["album"], extra_data)
        else:
            album = None

        return Song(
            name=data.get("title"),
            artists=(
                [Artist(name=a["name"], id=a["id"]) for a in data["artists"]]
                if data.get("artists") and len(data["artists"]) > 0
                else None
            ),
            duration=data.get("duration_seconds"),
            album=album,
            id=data.get("videoId"),
        )


class YTMusicPlaylist(Playlist):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return Playlist(
            name=data.get("title"),
            id=data.get("browseId", data.get("id")),
            owner=User(name=data["author"]) if data["author"] else None,
            description=data.get("description"),
            tracks=(
                [YTMusicSong.from_provider(x) for x in data["tracks"]]
                if data.get("tracks")
                else None
            ),
        )


class YTMusicUser(User):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return User(
            name=data.get("title"),
            id=data.get("browseId"),
            handle=data.get("name"),
        )
