"""Tests for DictStorage."""

# path: client/tests/storage/test_dict_storage.py

# --- Imports ---

import pytest

from client.storage import dict_storage

# --- Tests ---


@pytest.mark.asyncio
async def test_dict_storage_set_and_get():
    async with dict_storage.DictStorage() as storage:
        await storage.set("test_key", b"test_value")
        assert await storage.get("test_key") == b"test_value"


@pytest.mark.asyncio
async def test_dict_storage_delete():
    async with dict_storage.DictStorage() as storage:
        await storage.set("test_key", b"value")
        assert await storage.get("test_key") == b"value"
        await storage.delete("test_key")
        assert await storage.get("test_key") is None


@pytest.mark.asyncio
async def test_dict_storage_keys():
    async with dict_storage.DictStorage() as storage:
        await storage.set("prefix:a", b"1")
        await storage.set("prefix:b", b"2")
        await storage.set("other:c", b"3")
        assert sorted(await storage.keys("prefix:")) == ["prefix:a", "prefix:b"]
