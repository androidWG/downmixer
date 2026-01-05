from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from downmixer.file_tools import AudioCodecs
from downmixer.matching import MatchResult, match
from downmixer.types.library import Song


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
