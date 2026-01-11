from __future__ import annotations

from typing import Protocol


class LoggerLike(Protocol):
    """Defines the logging interface supported by all modules. Is essentially the same as standard lib's
    [`logging.Logger`](https://docs.python.org/3.14/library/logging.html#logging.Logger).
    """

    def debug(self, msg): ...
    def info(self, msg): ...
    def warning(self, msg): ...
    def error(self, msg, exc_info): ...
