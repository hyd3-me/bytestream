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
