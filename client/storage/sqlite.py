"""SQLite implementation of key-value storage."""

# path: client/storage/sqlite.py

# --- Imports ---

import aiosqlite

from client.storage.base import Storage

# --- Public API ---


class SQLiteStorage(Storage):
    def __init__(self, db_path: str):
        self._db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def __aenter__(self) -> "SQLiteStorage":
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

    async def set(self, key: str, value: bytes) -> None:
        if self._conn is None:
            raise RuntimeError("Storage is not opened. Use async with.")
        await self._conn.execute(
            "INSERT OR REPLACE INTO storage (key, value) VALUES (?, ?)",
            (key, value),
        )
        await self._conn.commit()

    async def get(self, key: str) -> bytes | None:
        if self._conn is None:
            raise RuntimeError("Storage is not opened. Use async with.")
        async with self._conn.execute(
            "SELECT value FROM storage WHERE key = ?", (key,)
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None

    async def delete(self, key: str) -> None:
        if self._conn is None:
            raise RuntimeError("Storage is not opened. Use async with.")
        await self._conn.execute("DELETE FROM storage WHERE key = ?", (key,))
        await self._conn.commit()

    async def keys(self, prefix: str) -> list[str]:
        if self._conn is None:
            raise RuntimeError("Storage is not opened. Use async with.")
        async with self._conn.execute(
            "SELECT key FROM storage WHERE key LIKE ?", (f"{prefix}%",)
        ) as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
