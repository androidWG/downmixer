"""This module provides adapter child classes that convert Spotify API data into the internal data models used by Downmixer. Note that the return values of the `from_provider` and `from_provider_list` methods are instances of the internal models, not the adapter classes themselves."""

from typing import Any

from downmixer.types.library import Album, Artist, Playlist, Song, User
from downmixer.utils import safe_get

__all__ = [
    "SpotifyArtist",
    "SpotifyAlbum",
    "SpotifySong",
    "SpotifyPlaylist",
    "SpotifyUser",
]


class SpotifyArtist(Artist):
    """Represents an artist from Spotify, converted to the internal model."""

    @classmethod
    def from_provider(
        cls, data: dict[str, Any], extra_data: dict[str, Any] = None
    ) -> "Artist":
        """Create a SpotifyArtist instance from Spotify API data.

        Args:
            data (dict[str, Any]): The Spotify API artist data.
            extra_data (dict[str, Any], optional): Additional data for conversion. Defaults to None.

        Returns:
            SpotifyArtist: The converted artist instance.
        """
        return Artist(
            name=data.get("name"),
            images=data.get("images"),
            genres=data.get("genres"),
            id=data.get("uri"),
            url=safe_get(data, "external_urls", "spotify"),
        )

    @classmethod
    def from_provider_list(
        cls, data: list[dict[str, Any]], extra_data: dict[str, Any] = None
    ) -> list["Artist"]:
        """Convert a list of Spotify API artist data to SpotifyArtist instances.

        Args:
            data (list[dict[str, Any]]): List of Spotify API artist data.
            extra_data (dict[str, Any], optional): Additional data for conversion. Defaults to None.

        Returns:
            list[SpotifyArtist]: List of converted artist instances.
        """
        return [cls.from_provider(x, extra_data) for x in data]


class SpotifyAlbum(Album):
    """Represents an album from Spotify, converted to the internal model."""

    @classmethod
    def from_provider(
        cls, data: dict[str, Any], extra_data: dict[str, Any] = None
    ) -> "Album":
        """Create a SpotifyAlbum instance from Spotify API data.

        Args:
            data (dict[str, Any]): The Spotify API album data.
            extra_data (dict[str, Any], optional): Additional data for conversion. Defaults to None.

        Returns:
            SpotifyAlbum: The converted album instance.
        """
        images = data.get("images") or []
        return Album(
            available_markets=data.get("available_markets"),
            name=data.get("name"),
            artists=SpotifyArtist.from_provider_list(data.get("artists") or []),
            date=data.get("release_date"),
            track_count=data.get("total_tracks"),
            cover=images[0].get("url") if images else None,
            id=data.get("uri"),
            url=safe_get(data, "external_urls", "spotify"),
        )

    @classmethod
    def from_provider_list(
        cls, data: list[Any], extra_data: dict = None
    ) -> list["Album"]:
        """Takes in a list of albums from the Spotify API and returns a list of SpotifyAlbums."""
        return [cls.from_provider(x["album"], extra_data) for x in data]


class SpotifySong(Song):
    """Represents a song from Spotify, converted to the internal model."""

    @classmethod
    def from_provider(
        cls, data: dict[str, Any], extra_data: dict[str, Any] = None
    ) -> "Song":
        """Create a SpotifySong instance from Spotify API data.

        Args:
            data (dict[str, Any]): The Spotify API track data.
            extra_data (dict[str, Any], optional): Additional data for conversion. Defaults to None.

        Returns:
            SpotifySong: The converted song instance.

        Raises:
            ValueError: If data is None.
        """
        if data is None:
            raise ValueError("Data cannot be None")
        elif "album" in data.keys():
            album = data["album"]
        elif extra_data and "album" in extra_data.keys():
            album = extra_data["album"]
        else:
            album = None

        album_images = album.get("images") or [] if album else []
        return Song(
            available_markets=data.get("available_markets"),
            name=data.get("name"),
            artists=SpotifyArtist.from_provider_list(data.get("artists") or []),
            album=(SpotifyAlbum.from_provider(album) if album else None),
            duration=(data["duration_ms"] / 1000 if data.get("duration_ms") is not None else None),
            date=data.get("release_date"),
            track_number=data.get("track_number"),
            isrc=safe_get(data, "external_ids", "isrc"),
            id=data.get("uri"),
            url=safe_get(data, "external_urls", "spotify"),
            cover=album_images[0].get("url") if album_images else None,
        )

    @classmethod
    def from_provider_list(
        cls, data: list[dict], extra_data: dict[str, Any] = None
    ) -> list["Song"]:
        """Convert a list of Spotify API track data to SpotifySong instances.

        Args:
            data (list[dict]): List of Spotify API track data.
            extra_data (dict[str, Any], optional): Additional data for conversion. Defaults to None.

        Returns:
            list[SpotifySong]: List of converted song instances.
        """
        if not data:
            return []
        if data[0].get("track"):
            return [cls.from_provider(x["track"], extra_data) for x in data]
        return [cls.from_provider(x, extra_data) for x in data]


class SpotifyPlaylist(Playlist):
    """Represents a playlist from Spotify, converted to the internal model."""

    @classmethod
    def from_provider(
        cls, data: dict[str, Any], extra_data: dict[str, Any] = None
    ) -> "Playlist":
        """Create a SpotifyPlaylist instance from Spotify API data.

        Args:
            data (dict[str, Any]): The Spotify API playlist data.
            extra_data (dict[str, Any], optional): Additional data for conversion. Defaults to None.

        Returns:
            SpotifyPlaylist: The converted playlist instance.
        """
        tracks_data = data.get("tracks") or {}
        return Playlist(
            name=data.get("name"),
            description=data.get("description"),
            tracks=(
                SpotifySong.from_provider_list(tracks_data["items"])
                if tracks_data.get("items")
                else None
            ),
            images=data.get("images"),
            fingerprint=data.get("snapshot_id"),
            id=data.get("uri"),
            url=safe_get(data, "external_urls", "spotify"),
            owner=SpotifyUser.from_provider(data["owner"]) if data.get("owner") else None,
        )


class SpotifyUser(User):
    """Represents a Spotify user, converted to the internal model."""

    @classmethod
    def from_provider(cls, data: Any, extra_data: dict = None) -> "User":
        """Create a SpotifyUser instance from Spotify API data.

        Args:
            extra_data:
            data (dict[str, Any]): The Spotify API user data.

        Returns:
            SpotifyUser: The converted user instance.
        """
        return User(
            name=data.get("display_name") or None,
            id=data.get("id"),
        )
