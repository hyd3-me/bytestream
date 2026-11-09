"""In-memory dict implementation of storage."""

# path: client/storage/dict_storage.py

# --- Imports ---

from client.storage.base import Storage

# --- Public API ---


class DictStorage(Storage):
    def __init__(self):
        self._data: dict[str, bytes] = {}

    async def get(self, key: str) -> bytes | None:
        return self._data.get(key)

    async def set(self, key: str, value: bytes) -> None:
        self._data[key] = value

    async def delete(self, key: str) -> None:
        self._data.pop(key, None)

    async def keys(self, prefix: str) -> list[str]:
        return [key for key in self._data if key.startswith(prefix)]
