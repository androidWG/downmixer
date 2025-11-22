from __future__ import annotations

import logging
from typing import Any, Optional
from urllib.request import urlopen

import mutagen
from mutagen.easyid3 import EasyID3
# noinspection PyProtectedMember
from mutagen.id3 import APIC, ID3, USLT

from downmixer.types.processing import Download

logger = logging.getLogger("downmixer").getChild(__name__)


def tag_download(download: Download, custom_tags: dict[str, str] | None = None):
    """Tag the Download with metadata from its `song` attribute, overriding existing metadata.

    Args:
        download (Download): Downloaded file to be tagged with song data.
        custom_tags (dict[str, str] | None): Dictionary of custom tags to add to the file.
    """
    logger.info(f"Tagging file {download.filename}")
    _save_easy_tag(download, custom_tags=custom_tags)

    has_cover = (
        download.song.album.cover is not None and len(download.song.album.cover) != 0
    )
    if download.song.lyrics or has_cover:
        _save_advanced_tag(download, has_cover)


def _save_easy_tag(download: Download, custom_tags: dict[str, str] | None = None):
    # Create keys before instance creation
    if custom_tags:
        logger.debug("Adding custom tags")
        for key, value in custom_tags.items():
            if not value or key.lower() in EasyID3.valid_keys:
                continue

            EasyID3.RegisterTXXXKey(key, key.upper())

    easy_id3 = mutagen.File(download.filename, easy=True)

    logger.debug("Deleting old tag information")
    easy_id3.delete()

    logger.debug(f"Filling with info from attached song '{download.song.title}'")
    easy_id3["title"] = download.song.name
    easy_id3["titlesort"] = download.song.name
    easy_id3["artist"] = download.song.all_artists
    easy_id3["isrc"] = _return_if_valid(download.song.isrc)
    easy_id3["album"] = _return_if_valid(download.song.album.name)
    easy_id3["date"] = _return_if_valid(download.song.date)
    easy_id3["originaldate"] = _return_if_valid(download.song.date)
    easy_id3["albumartist"] = _return_if_valid(download.song.album.artists)
    easy_id3["tracknumber"] = [
        _return_if_valid(download.song.track_number),
        _return_if_valid(download.song.album.track_count),
    ]
    # TODO: include all tags possible here, grab them from youtube/spotify if needed
    for key, value in custom_tags.items() if custom_tags else {}:
        if value:
            easy_id3[key] = value

    logger.info("Saving EasyID3 data to file")
    easy_id3.save()


def _save_advanced_tag(download: Download, has_cover: bool):
    id3 = ID3(download.filename)
    if download.song.lyrics:
        logger.debug("Adding lyrics")
        id3["USLT::'eng'"] = USLT(
            encoding=3, lang="eng", desc="Unsynced Lyrics", text=download.song.lyrics
        )
    if has_cover:
        url = download.song.album.cover
        logger.debug(f"Downloading cover image from URL {url}")

        with urlopen(url) as raw_image:
            id3["APIC"] = APIC(
                encoding=3,
                mime="image/jpeg",
                type=3,
                desc="Cover",
                data=raw_image.read(),
            )
    logger.info("Saving ID3 data to file")
    id3.save()


def _return_if_valid(value: Any | None) -> Optional[Any]:
    if value is None:
        return ""
    else:
        return value
