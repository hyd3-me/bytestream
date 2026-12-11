"""SQLite implementation of key-value storage."""

# path: client/storage/sqlite.py

# --- Imports ---

import functools
from pathlib import Path

import aiosqlite

from client.storage.base import Storage


def require_conn(func):
    @functools.wraps(func)
    async def wrapper(self, *args, **kwargs):
        if self._conn is None:
            raise RuntimeError("Storage is not opened. Use async with.")
        return await func(self, *args, **kwargs)

    return wrapper


# --- Public API ---


class SQLiteStorage(Storage):
    def __init__(self, db_path: str):
        self._db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def __aenter__(self) -> "SQLiteStorage":
        if self._db_path != ":memory:":
            Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(self._db_path)
        await self._conn.execute(
            "CREATE TABLE IF NOT EXISTS storage (key TEXT PRIMARY KEY, value BLOB)"
        )
        await self._conn.commit()
        return self

    async def __aexit__(self, *exc) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    @require_conn
    async def set(self, key: str, value: bytes) -> None:
        await self._conn.execute(
            "INSERT OR REPLACE INTO storage (key, value) VALUES (?, ?)",
            (key, value),
        )
        await self._conn.commit()

    @require_conn
    async def get(self, key: str) -> bytes | None:
        async with self._conn.execute(
            "SELECT value FROM storage WHERE key = ?", (key,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

    @require_conn
    async def delete(self, key: str) -> None:
        await self._conn.execute("DELETE FROM storage WHERE key = ?", (key,))
        await self._conn.commit()

    @require_conn
    async def keys(self, prefix: str) -> list[str]:
        async with self._conn.execute(
            "SELECT key FROM storage WHERE key LIKE ?", (f"{prefix}%",)
        ) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
