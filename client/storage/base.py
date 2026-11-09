"""Abstract base class for key-value storage."""

# path: client/storage/base.py

# --- Imports ---

from abc import ABC, abstractmethod

# --- Public API ---


class Storage(ABC):
    @abstractmethod
    def get(self, key: str) -> bytes | None:
        pass

    @abstractmethod
    def set(self, key: str, value: bytes) -> None:
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        pass

    @abstractmethod
    def keys(self, prefix: str) -> list[str]:
        pass
