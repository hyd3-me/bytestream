"""Tests for SQLite storage."""

# path: client/tests/storage/test_sqlite.py

# --- Imports ---

import pytest

from client.storage import sqlite

# --- Tests ---


@pytest.mark.asyncio
async def test_sqlite_storage_set_and_get():
    storage = sqlite.SQLiteStorage(":memory:")
    await storage.set("test_key", b"test_value")

    assert await storage.get("test_key") == b"test_value"


@pytest.mark.asyncio
async def test_sqlite_storage_delete():
    storage = sqlite.SQLiteStorage(":memory:")
    await storage.set("test_key", b"value")
    await storage.delete("test_key")
    assert await storage.get("test_key") is None


@pytest.mark.asyncio
async def test_sqlite_storage_keys():
    storage = sqlite.SQLiteStorage(":memory:")
    await storage.set("prefix:a", b"1")
    await storage.set("prefix:b", b"2")
    await storage.set("other:c", b"3")
    assert sorted(await storage.keys("prefix:")) == ["prefix:a", "prefix:b"]
