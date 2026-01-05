"""Defines base provider classes and give default lyrics, info and audio providers. For more information on Downmixer's providers system, refer to the [Providers](../../providers/index.md) page."""

from __future__ import annotations

import importlib
import inspect
import logging
import pkgutil
import sys
from pathlib import Path
from typing import Optional, Protocol

from downmixer import utils
from downmixer.providers.connections import Connection, NotConnectedException
from downmixer.providers.protocols import (
    SupportsAudioDownload,
    SupportsLibrary,
    SupportsLyrics,
)
from downmixer.types import LoggerLike
from downmixer.types.exceptions import NotInitializedError
from downmixer.utils.logging import ConsoleLogger

logger = logging.getLogger("downmixer").getChild(__name__)


class BaseProvider:
    _name: str = ""
    _pretty_name: str = ""
    _default_options: dict = {}

    connection: Connection = None
    client: object = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def pretty_name(self) -> str:
        return self._pretty_name

    def __init__(
        self,
        connection: Connection,
        options: Optional[dict] = None,
        logger: "LoggerLike" = ConsoleLogger(),
    ):
        """Initializes the provider object. If applicable, does not authenticate to the service.

        Args:
            options: Dictionary of options to pass to the provider. See documentation for each provider for
                available options.
            logger: Logger-like object to use for logging. If None, uses the default logger.
        """
        if any(char.isspace() for char in self.name):
            raise ValueError(
                "Provider name cannot contain whitespace characters. Use the 'pretty_name' attribute for human readable names."
            )

        self.options = utils.merge_dicts_with_priority(self._default_options, options)
        self.logger = logger

        self.connection = connection
        self.client = self.connection.client
        if not self.connection.ready:
            NotInitializedError()


def list_providers() -> list[type[BaseProvider]]:
    providers_path = str(Path(__file__).parent.absolute())
    current_package_name = sys.modules[__name__].__name__

    loaded: list[type[BaseProvider]] = []
    for loader, name, is_pkg in pkgutil.walk_packages([providers_path]):
        if is_pkg:
            imported = importlib.import_module(f"{current_package_name}.{name}")
            try:
                func = getattr(imported, "get_provider")
                loaded.append(func())
            except AttributeError:
                logger.error(
                    f"Module {current_package_name}.{name} does not contain a get_provider function"
                )
                continue

    return loaded


# noinspection PyProtocol
def list_protocols() -> list[type[Protocol]]:
    current_package_name = sys.modules[__name__].__name__

    imported = importlib.import_module(f"{current_package_name}.protocols")
    found = []
    for name, obj in imported.__dict__.items():
        if not inspect.isclass(obj):
            continue

        if issubclass(obj, Protocol) and obj is not Protocol:
            found.append(obj)

    return found


def get_protocols_and_providers(
    *proto: type[Protocol],
) -> dict[type[Protocol], list[type[BaseProvider]]]:
    if proto:
        protocol_list = proto
    else:
        protocol_list = list_protocols()
    provider_list = list_providers()

    found = {}
    for proto in protocol_list:
        for provider in provider_list:
            if isinstance(provider, proto):
                if proto not in found:
                    found[proto] = [provider]
                else:
                    found[proto].append(provider)

    return found
