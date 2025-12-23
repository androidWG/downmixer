from typing import Any

from downmixer.types.library import Album, Artist, Playlist, Song, User


class YTMusicArtist(Artist):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return Artist(name=data["artist"], id=data["browseId"])


class YTMusicAlbum(Album):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return Album(
            name=data["title"],
            id=data["browseId"],
            date=data.get("year"),
            artists=[YTMusicArtist.from_provider(data["artist"])],
        )


class YTMusicSong(Song):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return Song(
            name=data.get("title"),
            artists=(
                [Artist(name=a["name"], id=a["id"]) for a in data["artists"]]
                if data["artists"] and len(data["artists"]) > 0
                else None
            ),
            duration=data.get("duration_seconds"),
            album=(
                Album(name=data["album"]["name"], id=data["album"]["id"])
                if data["album"]
                else None
            ),
            id=data.get("videoId"),
        )


class YTMusicPlaylist(Playlist):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return Playlist(
            name=data.get("title"),
            id=data.get("browseId"),
            owner=User(name=data["author"]) if data["author"] else None,
        )


class YTMusicUser(User):
    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None):
        return User(
            name=data.get("title"),
            id=data.get("browseId"),
            handle=data.get("name"),
        )
