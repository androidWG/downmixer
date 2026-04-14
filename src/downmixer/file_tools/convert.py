import copy
import logging
import os
from pathlib import Path

from ffmpeg import FFmpeg

from downmixer.file_tools import Codec, Container
from downmixer.types.processing import LocalFile

logger = logging.getLogger("downmixer").getChild(__name__)

FALLBACK_BITRATE = "256k"
CODEC_MAP = {
    Container.MP3: Codec.MP3,
    Container.FLAC: Codec.FLAC,
    Container.WEBM: Codec.OPUS,
    Container.OGG: Codec.OPUS,
    Container.WAV: Codec.PCM,
}


class Converter:
    """A convenience class to convert a local file to another format using ffmpeg."""

    def __init__(
        self,
        local_file: LocalFile,
        codec: Codec = None,
        container: Container = Container.MP3,
        bitrate: str = None,
    ):
        """Holds information for FFmpeg to convert a download. By default, uses MP3 output container and 256kbps bitrate.

        Args:
            local_file (LocalFile): Downloaded file to be converted.
            codec (Codec): Output codec to use. If None, will be determined based on container format.
            container (Container): Output container format.
            bitrate (str): Bitrate in kbps as a string denoting value with a 'k' in the end. Passed directly into FFmpeg.
                If None, will default to the local_file's bitrate. If that is also None, defaults to `256k`.
        """
        self.local_file = local_file
        self.container = container

        if not codec:
            self.codec = CODEC_MAP[container]
        else:
            self.codec = codec

        if bitrate is not None:
            self.bitrate = bitrate
        elif not local_file.bitrate:
            self.bitrate = FALLBACK_BITRATE
        else:
            self.bitrate = f"{round(local_file.bitrate)}k"

    def convert(self) -> LocalFile:
        logger.info("Starting conversion")

        # TODO: Check if file already exists
        output = str(self.local_file.path).replace(
            self.local_file.path.suffix, "." + self.container.value
        )
        ffmpeg = (
            FFmpeg()
            .option("vn")
            .option("y")
            .input(str(self.local_file.path))
            .output(output, {"b:a": self.bitrate})
        )

        @ffmpeg.on("start")
        def on_start(arguments):
            logger.debug("Arguments: " + ", ".join(arguments))

        @ffmpeg.on("stderr")
        def on_stderr(line):
            logger.debug(line)

        @ffmpeg.on("progress")
        def on_progress(progress):
            logger.info(progress)

        @ffmpeg.on("terminated")
        def on_terminated():
            logger.critical("ffmpeg was terminated!")

        @ffmpeg.on("error")
        def on_error(code):
            logger.error(f"ffmpeg error code {code}")

        logger.info("Running ffmpeg")
        ffmpeg.execute()

        logger.debug("Creating copy of download object")
        edited_download = copy.copy(self.local_file)
        edited_download.path = Path(output)
        return edited_download
