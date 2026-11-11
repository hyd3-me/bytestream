"""Tests for client/keystore/browser/protection."""

# path: client/tests/browser/test_protection.py

# --- Imports ---

import pytest

from client.keystore.browser import protection as account_protection
from client.storage import dict_storage

# --- Tests ---


def test_get_protection_type_exists():
    assert hasattr(account_protection, "get_protection_type")
    assert callable(account_protection.get_protection_type)


@pytest.mark.asyncio
async def test_get_protection_type_returns_none_for_unknown_address():
    async with dict_storage.DictStorage() as storage:
        result = await account_protection.get_protection_type(storage, "0xunknown")
        assert result == {"type": "none"}


def test_set_pin_exists():
    assert hasattr(account_protection, "set_pin")
    assert callable(account_protection.set_pin)


@pytest.mark.asyncio
async def test_set_pin_stores_salt_and_hash():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        result = await account_protection.get_protection_type(storage, "0xabc")
        assert result["type"] == "pin"
        assert "salt" in result
        assert "hash" in result
        assert isinstance(result["salt"], bytes)
        assert isinstance(result["hash"], bytes)
        assert len(result["salt"]) > 0
        assert len(result["hash"]) > 0


def test_verify_pin_exists():
    assert hasattr(account_protection, "verify_pin")
    assert callable(account_protection.verify_pin)


@pytest.mark.asyncio
async def test_verify_pin_returns_true_for_correct_pin():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        assert await account_protection.verify_pin(storage, "0xabc", "1234") is True


@pytest.mark.asyncio
async def test_verify_pin_returns_false_for_wrong_pin():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        assert await account_protection.verify_pin(storage, "0xabc", "9999") is False


def test_is_locked_exists():
    assert hasattr(account_protection, "is_locked")
    assert callable(account_protection.is_locked)


@pytest.mark.asyncio
async def test_is_locked_returns_false_for_unknown_address():
    async with dict_storage.DictStorage() as storage:
        assert await account_protection.is_locked(storage, "0xunknown") is False


@pytest.mark.asyncio
async def test_is_locked_returns_true_after_max_attempts():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        for _ in range(account_protection.MAX_ATTEMPTS):
            await account_protection.verify_pin(storage, "0xabc", "0000")
        assert await account_protection.is_locked(storage, "0xabc") is True


@pytest.mark.asyncio
async def test_verify_pin_resets_counter_on_success():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        await account_protection.verify_pin(storage, "0xabc", "0000")
        await account_protection.verify_pin(storage, "0xabc", "0000")
        await account_protection.verify_pin(storage, "0xabc", "1234")

        # После успешного входа счетчик попыток должен быть удален
        raw_attempts = await storage.get("keystore:attempts:0xabc")
        assert raw_attempts is None


@pytest.mark.asyncio
async def test_is_locked_expires_after_lockout_period(mocker):
    async with dict_storage.DictStorage() as storage:
        mock_time = mocker.patch("client.keystore.browser.protection.time.time")
        mock_time.return_value = 1000.0

        await account_protection.set_pin(storage, "0xabc", "1234")
        for _ in range(account_protection.MAX_ATTEMPTS):
            await account_protection.verify_pin(storage, "0xabc", "0000")
        assert await account_protection.is_locked(storage, "0xabc") is True

        mock_time.return_value = 1000.0 + account_protection.LOCKOUT_SECONDS + 1
        assert await account_protection.is_locked(storage, "0xabc") is False


def test_clear_protection_exists():
    assert hasattr(account_protection, "clear_protection")
    assert callable(account_protection.clear_protection)


@pytest.mark.asyncio
async def test_clear_protection_resets_to_device_key():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        assert (await account_protection.get_protection_type(storage, "0xabc"))[
            "type"
        ] == "pin"
        await account_protection.clear_protection(storage, "0xabc")
        assert await account_protection.get_protection_type(storage, "0xabc") == {
            "type": "device_key"
        }


def test_set_device_key_protection_exists():
    assert hasattr(account_protection, "set_device_key_protection")
    assert callable(account_protection.set_device_key_protection)


@pytest.mark.asyncio
async def test_set_device_key_protection_sets_type():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_device_key_protection(storage, "0xabc")
        result = await account_protection.get_protection_type(storage, "0xabc")
        assert result == {"type": "device_key"}


@pytest.mark.asyncio
async def test_set_pin_overrides_device_key_protection():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_device_key_protection(storage, "0xabc")
        await account_protection.set_pin(storage, "0xabc", "1234")
        result = await account_protection.get_protection_type(storage, "0xabc")
        assert result["type"] == "pin"


def test_derive_pin_key_exists():
    assert hasattr(account_protection, "derive_pin_key")
    assert callable(account_protection.derive_pin_key)


@pytest.mark.asyncio
async def test_derive_pin_key_returns_32_bytes_deterministic():
    async with dict_storage.DictStorage() as storage:
        await account_protection.set_pin(storage, "0xabc", "1234")
        key1 = await account_protection.derive_pin_key(storage, "0xabc", "1234")
        key2 = await account_protection.derive_pin_key(storage, "0xabc", "1234")
        assert isinstance(key1, bytes)
        assert len(key1) == 32
        assert key1 == key2
