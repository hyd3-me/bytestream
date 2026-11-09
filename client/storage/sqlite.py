"""SQLite implementation of key-value storage."""

# path: client/storage/sqlite.py

# --- Imports ---

import sqlite3

# --- Public API ---


class SQLiteStorage:
    def __init__(self, db_path: str):
        self._conn = sqlite3.connect(db_path)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS storage (key TEXT PRIMARY KEY, value BLOB)"
        )
        self._conn.commit()

    def set(self, key: str, value: bytes) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO storage (key, value) VALUES (?, ?)",
            (key, value),
        )
        self._conn.commit()

    def get(self, key: str) -> bytes | None:
        cursor = self._conn.execute("SELECT value FROM storage WHERE key = ?", (key,))
        row = cursor.fetchone()
        if row is None:
            return None
        return row[0]
