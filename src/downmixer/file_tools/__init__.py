"""Code relating to the manipulation of files - converting and tagging audio files specifically."""

from enum import Enum


class Codec(Enum):
    """Audio encoding format (how the audio data is encoded)."""

    FLAC = "flac"
    MP3 = "mp3"
    OPUS = "opus"
    VORBIS = "vorbis"
    AAC_HE = "mp4a.40.5"
    AAC_LC = "mp4a.40.2"
    PCM = "pcm"


class Container(Enum):
    """Audio file container format (determines file extension).

    Some codecs are also their own container (FLAC uses .flac, MP3 uses .mp3),
    while others are not (Opus and Vorbis use .ogg).
    """

    FLAC = "flac"
    MP3 = "mp3"
    OGG = "ogg"
    MP4 = "mp4"
    WAV = "wav"
    OPUS = "opus"
    WEBM = "webm"
