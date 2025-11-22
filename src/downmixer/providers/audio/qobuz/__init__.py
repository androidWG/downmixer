# adapted from qobuz-dl by vikito98 (https://github.com/vitiko98/qobuz-dl)

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import time
from pathlib import Path
from typing import Any, Optional

import requests

from downmixer import matching
from downmixer.file_tools import AudioCodecs
from downmixer.providers import BaseAudioProvider
from downmixer.providers.audio.qobuz.bundle import Bundle
from downmixer.types.library import Album, Artist, Song
from downmixer.types.processing import Download
from downmixer.types.search import AudioSearchResult

_logger = logging.getLogger("downmixer").getChild(__name__)

QL_DOWNGRADE = "FormatRestrictedByFormatAvailability"
API_ENDPOINT = "https://play.qobuz.com/"


class InvalidAppSecretError(BaseException):
    pass


class IneligibleError(BaseException):
    pass


async def _download(filename: Path, url):
    r = requests.get(url, allow_redirects=True, stream=True)
    total = int(r.headers.get("content-length", 0))
    download_size = 0
    with open(filename, "wb") as file:
        for data in r.iter_content(chunk_size=1024):
            size = file.write(data)
            download_size += size

    if total != download_size:
        # https://stackoverflow.com/questions/69919912/requests-iter-content-thinks-file-is-complete-but-its-not
        raise ConnectionError("File download was interrupted for " + str(filename))


def search_result_from_qobuz(
    original_song: Song, result_song: Song
) -> AudioSearchResult:
    return AudioSearchResult(
        provider="qobuz",
        original_song=original_song,
        result_song=result_song,
        match=matching.match(original_song, result_song),
        download_url=result_song.url,
    )


def artist_from_qobuz(data: dict[str, Any]) -> Artist:
    return Artist(name=data.get("name"), id=data.get("id"))


def album_from_qobuz(data: dict[str, Any]) -> Album:
    return Album(
        name=data["title"],
        id=data["id"],
        artists=[artist_from_qobuz(data["artist"]) if data.get("artist") else None],
        date=data.get("release_date_original"),
        cover=data.get("image").get("large"),
    )


def song_from_qobuz(data: dict[str, Any]) -> Song:
    artists = [artist_from_qobuz(data["performer"])]

    return Song(
        name=data.get("title"),
        artists=artists,
        album=album_from_qobuz(data["album"]) if data["album"] else None,
        duration=data.get("duration"),
        url=f"{API_ENDPOINT}{'tracks'}/{data.get('id', '')}",
        id=data.get("id"),
    )


class QobuzAudioProvider(BaseAudioProvider):
    """Qobuz audio provider implementation."""

    _name = "qobuz"
    _default_options = {
        "quality": 6,
        "email": None,
        "password": None,
        "downgrade_quality": False,
    }

    def __init__(
        self, options: Optional[dict] = None, logger: "LoggerLike" = None
    ) -> None:
        if not logger:
            logger = _logger

        super().__init__(options, logger)

        qobuz_bundle = Bundle()

        self.secrets = qobuz_bundle.get_secrets().values()
        self.sec = None
        self.app_id = qobuz_bundle.get_app_id()
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:83.0) Gecko/20100101 Firefox/83.0",
                "X-App-Id": self.app_id,
                "Content-Type": "application/json;charset=UTF-8",
            }
        )
        self.base = "https://www.qobuz.com/api.json/0.2/"

        self._login(options["email"], options["password"])
        self._get_secrets()

    def _test_secret(self, sec):
        try:
            asyncio.run(self._get_track_url(5966783, 5, sec=sec))
            return True
        except InvalidAppSecretError:
            return False

    def _get_secrets(self):
        for secret in self.secrets:
            if not secret:
                continue

            if self._test_secret(secret):
                self.sec = secret
                break

        if self.sec is None:
            raise InvalidAppSecretError("Can't find any valid app secret.\n")

    async def _get_track_meta(self, id):
        params = {"track_id": id}
        return await self._api_call("track/get", params)

    async def _get_track_url(self, id, format_id, **kwargs):
        unix = time.time()
        track_id = id
        fmt_id = format_id
        if int(fmt_id) not in (5, 6, 7, 27):
            raise ValueError("Invalid quality id: choose between 5, 6, 7 or 27")
        r_sig = "trackgetFileUrlformat_id{}intentstreamtrack_id{}{}{}".format(
            fmt_id, track_id, unix, kwargs.get("sec", self.sec)
        )
        r_sig_hashed = hashlib.md5(r_sig.encode("utf-8")).hexdigest()
        params = {
            "request_ts": unix,
            "request_sig": r_sig_hashed,
            "track_id": track_id,
            "format_id": fmt_id,
            "intent": "stream",
        }

        return await self._api_call("track/getFileUrl", params)

    async def _search_tracks(self, query, limit=10):
        params = {"query": query, "limit": limit}
        return await self._api_call("track/search", params)

    async def _api_call(self, endpoint, params):
        r = self.session.get(self.base + endpoint, params=params)
        if endpoint == "user/login":
            if r.status_code == 401:
                raise ValueError("Invalid credentials.")
            elif r.status_code == 400:
                raise ValueError("Invalid app id.")
            else:
                self.logger.info("Logged: OK")
        elif (
            endpoint in ["track/getFileUrl", "favorite/getUserFavorites"]
            and r.status_code == 400
        ):
            raise InvalidAppSecretError(f"Invalid app secret: {r.json()}.")

        r.raise_for_status()
        return r.json()

    async def download(
        self, result: AudioSearchResult, path: Path
    ) -> Optional[Download]:
        song_id = result.result_song.id
        parse = await self._get_track_url(song_id, self.options["quality"])

        if "sample" in parse or not parse["sampling_rate"]:
            self.logger.info(f"Demo. Skipping")
            return None

        meta = await self._get_track_meta(song_id)
        track_title = _get_title(meta)
        artist = _safe_get(meta, "performer", "name")
        self.logger.info(f"Downloading: {artist} - {track_title}")

        quality_met = await self._is_quality_met(parse)

        if not self.options["downgrade_quality"] and not quality_met:
            self.logger.info(
                f"Skipping {track_title} as it doesn't " "meet quality requirement"
            )
            return None

        is_mp3 = True if int(self.options["quality"]) == 5 else False
        extension = ".mp3" if is_mp3 else ".flac"

        try:
            url = parse["url"]
        except KeyError:
            self.logger.warning(f"Track not available for download")
            return None

        filename: Path = path.joinpath(str(result.result_song.id) + extension)

        await _download(filename, url)
        self.logger.info(f"Completed")

        bitrate = (parse["bit_depth"] * (parse["sampling_rate"] * 1000) * 2) / 1000

        return Download.from_parent(
            parent=result,
            filename=filename,
            bitrate=bitrate,
            audio_codec=AudioCodecs(extension[1:]),
        )

    async def search(self, song: Song) -> list[AudioSearchResult] | Song:
        if song.isrc:
            query = song.isrc
        else:
            query = song.title

        item_list: list[AudioSearchResult] = []

        results = await self._search_tracks(query)
        for i in results["tracks"]["items"]:
            result_song = song_from_qobuz(i)
            item_list.append(search_result_from_qobuz(song, result_song))

        return item_list

    async def _is_quality_met(self, song_info) -> bool:
        if int(self.options["quality"]) != 5:
            restrictions = song_info.get("restrictions")
            if isinstance(restrictions, list):
                if any(
                    restriction.get("code") == QL_DOWNGRADE
                    for restriction in restrictions
                ):
                    return False

        return True

    def _login(self, email, password):
        params = {
            "email": email,
            "password": hashlib.md5(password.encode("utf-8")).hexdigest(),
            "app_id": self.app_id,
        }

        usr_info = asyncio.get_event_loop().run_until_complete(
            self._api_call("user/login", params)
        )

        if not usr_info["user"]["credential"]["parameters"]:
            raise IneligibleError("Free accounts are not eligible to download tracks.")

        self.uat = usr_info["user_auth_token"]
        self.session.headers.update({"X-User-Auth-Token": self.uat})
        self.label = usr_info["user"]["credential"]["parameters"]["short_label"]

        self.logger.info(f"Membership: {self.label}")

    def _get_extra(self, item, dirn, extra="cover.jpg", og_quality=False):
        extra_file = os.path.join(dirn, extra)
        if os.path.isfile(extra_file):
            self.logger.info(f"{extra} was already downloaded")
            return
        _download(item.replace("_600.", "_org.") if og_quality else item, extra_file)


def _get_description(item: dict, track_title, multiple=None):
    downloading_title = f"{track_title} "
    f'[{item["bit_depth"]}/{item["sampling_rate"]}]'
    if multiple:
        downloading_title = f"[Disc {multiple}] {downloading_title}"
    return downloading_title


def _get_title(item_dict):
    album_title = item_dict["title"]
    version = item_dict.get("version")
    if version:
        album_title = (
            f"{album_title} ({version})"
            if version.lower() not in album_title.lower()
            else album_title
        )
    return album_title


def _safe_get(d: dict, *keys, default=None):
    """A replacement for chained `get()` statements on dicts:
    >>> d = {'foo': {'bar': 'baz'}}
    >>> _safe_get(d, 'baz')
    None
    >>> _safe_get(d, 'foo', 'bar')
    'baz'
    """
    curr = d
    res = default
    for key in keys:
        res = curr.get(key, default)
        if res == default or not hasattr(res, "__getitem__"):
            return res
        else:
            curr = res
    return res
