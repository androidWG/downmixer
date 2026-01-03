from __future__ import annotations

import abc
from functools import wraps
from typing import Optional

from downmixer import utils
from downmixer.types import LoggerLike
from downmixer.types.library import ResourceType
from downmixer.utils.logging import ConsoleLogger


class Connection(metaclass=abc.ABCMeta):
    _default_options: dict = {}
    _initialized: bool = False
    _client: object = None

    def __init__(
        self, options: Optional[dict] = None, logger: "LoggerLike" = ConsoleLogger()
    ):
        self.options = utils.merge_dicts_with_priority(self._default_options, options)
        self.logger = logger

    @property
    def client(self):
        return self._client

    @property
    def ready(self) -> bool:
        return self._initialized

    @abc.abstractmethod
    def initialize(self) -> bool:
        """Initializes the connection to the provider. Should set the `initialized` attribute to True if successful."""
        raise NotImplementedError

    @abc.abstractmethod
    def check_valid_url(self, url: str, type_filter: list[ResourceType] = None) -> bool:
        """Checks if a URL or URI is valid for this provider.

        Args:
            url:
            type_filter:
        """
        raise NotImplementedError

    @abc.abstractmethod
    def get_resource_type(self, value: str) -> ResourceType | None:
        """Determines the `ResourceType` of a URL or URI for this provider.

        Returns:
            Instance of `ResourceType` enum.
        """
        raise NotImplementedError


class AuthenticatedConnection(Connection):
    _authenticated: bool = False

    @property
    def ready(self):
        return self._initialized and self._authenticated

    @abc.abstractmethod
    def authenticate(self, **kwargs) -> bool:
        """Authenticates to the provider. Should set the `authenticated` attribute to True if successful."""
        raise NotImplementedError

    def require_authentication(self, func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not self._authenticated or not self._initialized:
                raise NotAuthenticatedException(
                    "This platform requires authentication to perform this action."
                )
            return func(*args, **kwargs)

        return wrapper


class NotConnectedException(Exception):
    """Exception raised when trying to use a provider without being connected."""

    pass


class NotAuthenticatedException(Exception):
    """Exception raised when trying to use a provider without being authenticated."""

    pass
