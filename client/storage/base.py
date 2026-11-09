"""Abstract base class for key-value storage."""

# path: client/storage/base.py

# --- Imports ---

from abc import ABC, abstractmethod

# --- Public API ---


class Storage(ABC):
    @abstractmethod
    async def get(self, key: str) -> bytes | None:
        pass

    @abstractmethod
    async def set(self, key: str, value: bytes) -> None:
        pass

    @abstractmethod
    async def delete(self, key: str) -> None:
        pass

    @abstractmethod
    async def keys(self, prefix: str) -> list[str]:
        pass

    async def __aenter__(self) -> "Storage":
        return self

    async def __aexit__(self, *exc) -> None:
        pass
