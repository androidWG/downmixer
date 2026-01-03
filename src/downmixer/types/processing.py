from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from warnings import deprecated

from downmixer.file_tools import AudioCodecs
from downmixer.matching import MatchResult, match
from downmixer.types.library import Song
from downmixer.types.search import AudioSearchResult


@deprecated("Use LocalFile instead")
@dataclass
class Download(AudioSearchResult):
    """A child of `AudioSearchResult` which has been successfully downloaded. Contains data about the downloaded
    file and its path.

    Attributes:
        filename (Path): Path to the downloaded song on the system.
        bitrate (float): The file's bitrate in kbps.
        audio_codec (AudioCodecs): One of the supported audio codecs from `AudioCodecs` enum.
    """

    filename: Path
    bitrate: float
    audio_codec: AudioCodecs

    @classmethod
    def from_parent(
        cls,
        parent: AudioSearchResult,
        filename: Path,
        bitrate: float,
        audio_codec: AudioCodecs,
    ):
        """Make a Download instance with the information from a parent `AudioSearchResult` class.

        Args:
            parent (AudioSearchResult): The class instance being used.
            filename (Path): Path to the downloaded song on the system.
            bitrate (float): The file's bitrate in kbps.
            audio_codec (AudioCodecs): One of the supported audio codecs from `AudioCodecs` enum.

        Returns:
            cls (Download): Download instance with attributes from the `parent` object and other provided info.
        """
        return cls(
            provider=parent.provider,
            match=parent.match,
            result_song=parent.result_song,
            original_song=parent.original_song,
            download_url=parent.download_url,
            filename=filename,
            bitrate=bitrate,
            audio_codec=audio_codec,
        )


@dataclass
class LocalFile:
    source: Song
    original: Song

    path: Path
    audio_codec: AudioCodecs
    size: Optional[int] = None  # in bytes
    bitrate: Optional[float] = None  # in Kbps

    match: MatchResult = None

    def __post_init__(self):
        self.match = match(self.source, self.original)
