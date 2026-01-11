from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Optional, TypeVar

from downmixer.types.library import BaseLibraryItem, ResourceType

T = TypeVar("T", bound=BaseLibraryItem)


@dataclass
class SearchResult(Generic[T]):
    """Holds data about a generic result from a provider."""

    provider: str
    result: T
    source: Optional[T] = None

    @property
    def resource_type(self) -> ResourceType:
        return type(self.result).get_resource_type()

    def __getattr__(self, name: str):
        """Delegate attribute access to the wrapped result object."""
        return getattr(self.result, name)

    def __dir__(self):
        """Include wrapped result's attributes in dir() for better introspection/IDE completion."""
        return sorted(set(super().__dir__() + list(dir(self.result))))
