"""Tests for SQLite storage."""

# path: client/tests/storage/test_sqlite.py

# --- Imports ---

import pytest

from client.storage import sqlite

# --- Tests ---


def test_sqlite_storage_set_and_get():
    storage = sqlite.SQLiteStorage(":memory:")
    storage.set("test_key", b"test_value")

    assert storage.get("test_key") == b"test_value"


def test_sqlite_storage_delete():
    storage = sqlite.SQLiteStorage(":memory:")
    storage.set("test_key", b"value")
    storage.delete("test_key")
    assert storage.get("test_key") is None


def test_sqlite_storage_keys():
    storage = sqlite.SQLiteStorage(":memory:")
    storage.set("prefix:a", b"1")
    storage.set("prefix:b", b"2")
    storage.set("other:c", b"3")
    assert sorted(storage.keys("prefix:")) == ["prefix:a", "prefix:b"]
