"""Tests for client/keystore/tab/tab_state."""

# path: client/tests/tab/test_tab_state.py

# --- Imports ---

import pytest

from client.keystore.tab import tab_state as master_keys
from client.storage import dict_storage

# --- Tests ---


def test_list_known_addresses_exists():
    assert hasattr(master_keys, "list_known_addresses")
    assert callable(master_keys.list_known_addresses)


def test_set_current_master_key_id_exists():
    assert hasattr(master_keys, "set_current_master_key_id")
    assert callable(master_keys.set_current_master_key_id)


def test_get_current_master_key_id_exists():
    assert hasattr(master_keys, "get_current_master_key_id")
    assert callable(master_keys.get_current_master_key_id)


@pytest.mark.asyncio
async def test_set_and_get_current_master_key_id_roundtrip():
    async with dict_storage.DictStorage() as storage:
        await master_keys.set_current_master_key_id(storage, "0xabc", "mkid_1")
        assert await master_keys.get_current_master_key_id(storage, "0xabc") == "mkid_1"


@pytest.mark.asyncio
async def test_list_known_addresses_returns_addresses_with_current_key():
    async with dict_storage.DictStorage() as storage:
        await master_keys.set_current_master_key_id(storage, "0xaaa", "mkid_a1")
        await master_keys.set_current_master_key_id(storage, "0xbbb", "mkid_b1")

        result = await master_keys.list_known_addresses(storage)

        assert sorted(result) == ["0xaaa", "0xbbb"]


@pytest.mark.asyncio
async def test_list_known_addresses_returns_empty_when_no_current_keys():
    async with dict_storage.DictStorage() as storage:
        assert await master_keys.list_known_addresses(storage) == []


def test_set_active_address_exists():
    assert hasattr(master_keys, "set_active_address")
    assert callable(master_keys.set_active_address)


def test_get_active_address_exists():
    assert hasattr(master_keys, "get_active_address")
    assert callable(master_keys.get_active_address)


def test_set_and_get_active_address_roundtrip():
    master_keys.set_active_address("0xabc")

    assert master_keys.get_active_address() == "0xabc"


def test_set_active_address_normalizes_to_lowercase():
    master_keys.set_active_address("0xAbCdEf")

    assert master_keys.get_active_address() == "0xabcdef"
