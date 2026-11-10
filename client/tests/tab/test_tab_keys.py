"""Tests for client/keystore/tab/tab_keys."""

# path: client/tests/tab/test_tab_keys.py

# --- Imports ---

import pytest

from client.keystore.tab import tab_keys
from client.storage import dict_storage

# --- Tests ---


def test_set_tab_secret_exists():
    assert hasattr(tab_keys, "set_tab_secret")
    assert callable(tab_keys.set_tab_secret)


def test_get_tab_secret_exists():
    assert hasattr(tab_keys, "get_tab_secret")
    assert callable(tab_keys.get_tab_secret)


@pytest.mark.asyncio
async def test_set_and_get_tab_secret_roundtrip():
    secret = b"\xab" * 32
    async with dict_storage.DictStorage() as storage:
        await tab_keys.set_tab_secret(storage, secret)
        assert await tab_keys.get_tab_secret(storage) == secret


def test_store_master_key_for_tab_exists():
    assert hasattr(tab_keys, "store_master_key_for_tab")
    assert callable(tab_keys.store_master_key_for_tab)


def test_load_master_key_for_tab_exists():
    assert hasattr(tab_keys, "load_master_key_for_tab")
    assert callable(tab_keys.load_master_key_for_tab)


@pytest.mark.asyncio
async def test_store_and_load_master_key_for_tab_roundtrip():
    master_key_id = "mkid_1"
    ciphertext = b"\xab" * 48
    nonce = b"\xcd" * 12

    async with dict_storage.DictStorage() as storage:
        await tab_keys.store_master_key_for_tab(storage, master_key_id, ciphertext, nonce)
        loaded = await tab_keys.load_master_key_for_tab(storage, master_key_id)

    assert loaded == (ciphertext, nonce)
