"""Tests for client/keystore/browser/recovery."""

# path: client/tests/browser/test_recovery.py

# --- Imports ---

import pytest

from client.keystore.browser import recovery as master_keys
from client.storage import dict_storage

# --- Tests ---


def test_store_master_key_for_recovery_exists():
    assert hasattr(master_keys, "store_master_key_for_recovery")
    assert callable(master_keys.store_master_key_for_recovery)


def test_load_master_key_for_recovery_exists():
    assert hasattr(master_keys, "load_master_key_for_recovery")
    assert callable(master_keys.load_master_key_for_recovery)


@pytest.mark.asyncio
async def test_store_and_load_master_key_for_recovery_roundtrip():
    from client.storage import dict_storage

    master_key_id = "mkid_1"
    ciphertext = b"\xab" * 48
    nonce = b"\xcd" * 12

    async with dict_storage.DictStorage() as storage:
        await master_keys.store_master_key_for_recovery(
            storage, master_key_id, ciphertext, nonce
        )
        loaded = await master_keys.load_master_key_for_recovery(storage, master_key_id)

    assert loaded == (ciphertext, nonce)


def test_delete_master_key_exists():
    assert hasattr(master_keys, "delete_master_key")
    assert callable(master_keys.delete_master_key)


@pytest.mark.asyncio
async def test_delete_master_key_removes_recovery_store():
    master_key_id = "mkid_1"
    async with dict_storage.DictStorage() as storage:
        await master_keys.store_master_key_for_recovery(
            storage, master_key_id, b"\xaa" * 48, b"\x01" * 12
        )
        await master_keys.delete_master_key(storage, master_key_id)
        assert (
            await master_keys.load_master_key_for_recovery(storage, master_key_id)
            is None
        )
