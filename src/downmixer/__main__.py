import argparse
import asyncio
import json
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Any, Protocol

from downmixer import log, processing, providers
from downmixer.providers import SupportsAudioDownload, SupportsLibrary
from downmixer.providers.protocols import SupportsLyrics
from downmixer.types.library import ResourceType

logger = logging.getLogger("downmixer").getChild(__name__)


def get_choices(proto: type[Protocol]) -> list[Any]:
    return [x.__name__ for x in providers.get_protocols_and_providers(proto).values()]

parser = argparse.ArgumentParser(
    prog="downmixer", description="Easily sync tracks from any streaming service."
)
parser.add_argument("procedure", choices=["download"])
parser.add_argument(
    "id",
    help="A valid Spotify ID, URI or URL for a track, album or playlist.",
)
parser.add_argument(
    "-t",
    "--threads",
    default=3,
    type=int,
    help="Number of threads to use for parallel downloads.",
)
parser.add_argument(
    "-o",
    "--output-folder",
    type=Path,
    default=os.curdir,
    dest="output",
    help="Path to the folder in which the final processed files will be placed.",
)

choices = get_choices()
parser.add_argument(
    "-ip",
    "--info-provider",
    type=str,
    default="SpotifyProvider",
    choices=get_choices(SupportsLibrary),
    help=f"Info provider extending BaseProvider to use. Defaults to 'SpotifyProvider'.",
)
parser.add_argument(
    "-ip-settings",
    "--info-provider-settings",
    type=str,
    default=None,
    help="Settings for the info provider as a JSON string. See documentation for available options for each provider.",
)
parser.add_argument(
    "-ap",
    "--audio-provider",
    type=str,
    default="YTMusicProvider",
    choices=get_choices(SupportsAudioDownload),
    help=f"Audio provider extending BaseProvider to use. Defaults to 'YTMusicProvider'.",
)
parser.add_argument(
    "-ap-settings",
    "--audio-provider-settings",
    type=str,
    default=None,
    help="Settings for the audio provider as a JSON string. See documentation for available options for each provider.",
)
parser.add_argument(
    "-lp",
    "--lyrics-provider",
    type=str,
    default=None,
    choices=get_choices(SupportsLyrics),
    help=f"Lyrics provider extending BaseProvider to use. Defaults to None.",
)
parser.add_argument(
    "-lp-settings",
    "--lyrics-provider-settings",
    type=str,
    default=None,
    help="Settings for the lyrics provider as a JSON string. See documentation for available options for each provider.",
)
args = parser.parse_args()


def command_line():
    log.setup_logging(debug=True)

    if args.procedure == "download":
        logger.info("Running download command")

        with tempfile.TemporaryDirectory() as temp:
            logger.debug(f"temp folder: {temp}")

            list_providers = providers.list_providers()
            selected_info_provider = [
                x
                for x in list_providers
                if x.__name__ == args.info_provider
            ][0]
            selected_audio_provider = [
                x
                for x in list_providers
                if x.__name__ == args.audio_provider
            ][0]
            selected_lyrics_provider = [
                x
                for x in list_providers
                if x.__name__ == args.lyrics_provider
            ][0]

            ip_settings = (
                json.loads(args.info_provider_settings)
                if args.info_provider_settings
                else None
            )
            ap_settings = (
                json.loads(args.audio_provider_settings)
                if args.audio_provider_settings
                else None
            )
            lp_settings = (
                json.loads(args.lyrics_provider_settings)
                if args.lyrics_provider_settings
                else None
            )

            processor = processing.BasicProcessor(
                selected_info_provider(ip_settings),
                selected_audio_provider(ap_settings),
                selected_lyrics_provider(lp_settings),
                args.output,
                Path(temp),
                args.threads,
            )

            logger.debug(
                f"Initialized processor with providers: {processor.info_provider.__class__.__name__}, "
                f"{selected_audio_provider.__class__.__name__}, "
                f"{processor.lyrics_provider.__class__.__name__}"
            )

            if not processor.info_provider.check_valid_url(
                args.id,
                [ResourceType.SONG, ResourceType.PLAYLIST, ResourceType.ALBUM],
            ):
                raise ValueError("id provided isn't valid")
            rtype = processor.info_provider.get_resource_type(args.id)

            start = time.time()
            if rtype == ResourceType.SONG:
                logger.info("Downloading one track")
                asyncio.run(processor.process_song(args.id))
            else:
                logger.info("Downloading many tracks")
                loop = asyncio.new_event_loop()
                loop.run_until_complete(processor.process_playlist(args.id))
                loop.close()

            logger.info(f"Finished processing in {time.time() - start} seconds")

    exit()


if __name__ == "__main__":
    command_line()
