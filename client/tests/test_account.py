"""Tests for client/keystore/account."""

# path: client/tests/test_account.py

# --- Imports ---

import secrets

import pytest
from eth_account.messages import encode_defunct
from web3 import Web3

from client import crypto, utils
from client.keystore import account, at_rest
from client.protocol import exchange
from client.keystore.browser import (
    device,
    packages as browser_packages,
    protection,
    recovery,
)
from client.keystore.browser import secrets as browser_secrets
from client.keystore.memory import session
from client.signing import provider as signing_provider
from client.tests import helpers
from client.keystore.tab import tab_keys, tab_state
from client.storage import dict_storage

# --- Tests ---


def test_restore_tab_session_exists():
    assert hasattr(account, "restore_tab_session")
    assert callable(account.restore_tab_session)


@pytest.mark.asyncio
async def test_restore_tab_session_returns_no_active_session_when_empty():
    async with dict_storage.DictStorage() as storage:
        result = await account.restore_tab_session(storage)
        assert result == {"status": "no_active_session"}


@pytest.mark.asyncio
async def test_restore_tab_session_returns_no_tab_secret_when_secret_missing():
    async with dict_storage.DictStorage() as storage:
        tab_state.set_active_address("0xabc")
        result = await account.restore_tab_session(storage)
        assert result == {"status": "no_tab_secret"}


@pytest.mark.asyncio
async def test_restore_tab_session_unlocks_and_returns_ok(master_key):
    async with dict_storage.DictStorage() as storage:
        address = "0xabc"
        mkid = "mkid_1"
        tab_secret = secrets.token_bytes(32)
        ciphertext, nonce = at_rest.encrypt_master_key(master_key, tab_secret)

        tab_state.set_active_address(address)
        await tab_state.set_current_master_key_id(storage, address, mkid)
        await tab_keys.set_tab_secret(storage, tab_secret)
        await tab_keys.store_master_key_for_tab(storage, mkid, ciphertext, nonce)

        result = await account.restore_tab_session(storage)

        assert result == {"status": "ok", "master_key_id": mkid}
        assert session.is_session_active(address) is True


def test_unlock_account_exists():
    assert hasattr(account, "unlock_account")
    assert callable(account.unlock_account)


@pytest.mark.asyncio
async def test_unlock_account_returns_no_master_key_for_unknown_address():
    async with dict_storage.DictStorage() as storage:
        result = await account.unlock_account(storage, "0xunknown")
        assert result == {"status": "no_master_key"}


@pytest.mark.asyncio
async def test_unlock_account_with_device_key_unlocks_and_returns_ok(master_key, mocker):
    mocker.patch("client.keystore.browser.device.get_or_create_device_key", return_value=b"\x01" * 32)
    async with dict_storage.DictStorage() as storage:
        address = "0xabc"
        mkid = "mkid_1"

        device_key = await device.get_or_create_device_key()
        ciphertext, nonce = at_rest.encrypt_master_key(master_key, device_key)
        await recovery.store_master_key_for_recovery(storage, mkid, ciphertext, nonce)
        await protection.set_device_key_protection(storage, address)
        await tab_state.set_current_master_key_id(storage, address, mkid)

        result = await account.unlock_account(storage, address)

        assert result == {"status": "ok", "master_key_id": mkid}
        assert session.is_session_active(address) is True


@pytest.mark.asyncio
async def test_unlock_account_returns_pin_required_when_pin_missing():
    async with dict_storage.DictStorage() as storage:
        address = "0xabc"
        await protection.set_pin(storage, address, "1234")

        result = await account.unlock_account(storage, address)

        assert result == {"status": "pin_required"}


@pytest.mark.asyncio
async def test_unlock_account_returns_wrong_pin_for_incorrect_pin():
    async with dict_storage.DictStorage() as storage:
        address = "0xabc"
        await protection.set_pin(storage, address, "1234")

        result = await account.unlock_account(storage, address, "9999")

        assert result == {"status": "wrong_pin"}


@pytest.mark.asyncio
async def test_unlock_account_returns_locked_when_locked():
    async with dict_storage.DictStorage() as storage:
        address = "0xabc"
        await protection.set_pin(storage, address, "1234")
        for _ in range(protection.MAX_ATTEMPTS):
            await protection.verify_pin(storage, address, "0000")

        result = await account.unlock_account(storage, address, "1234")

        assert result == {"status": "locked"}


@pytest.mark.asyncio
async def test_unlock_account_sets_active_address(master_key, mocker):
    mocker.patch("client.keystore.browser.device.get_or_create_device_key", return_value=b"\x01" * 32)
    async with dict_storage.DictStorage() as storage:
        address = "0xabc"
        mkid = "mkid_1"

        device_key = await device.get_or_create_device_key()
        ciphertext, nonce = at_rest.encrypt_master_key(master_key, device_key)
        await recovery.store_master_key_for_recovery(storage, mkid, ciphertext, nonce)
        await protection.set_device_key_protection(storage, address)
        await tab_state.set_current_master_key_id(storage, address, mkid)

        await account.unlock_account(storage, address)

        assert tab_state.get_active_address() == address


def test_setup_new_account_exists():
    assert hasattr(account, "setup_new_account")
    assert callable(account.setup_new_account)


@pytest.mark.asyncio
async def test_setup_new_account_returns_ok_with_master_key_id(test_account, mock_device_key):
    async with dict_storage.DictStorage() as storage:
        async with helpers.LocalSignerProvider(test_account) as provider:
            result = await account.setup_new_account(storage, provider)

        assert result["status"] == "ok"
        assert "master_key_id" in result
        assert isinstance(result["master_key_id"], str)
        assert result["master_key_id"]


@pytest.mark.asyncio
async def test_setup_new_account_persists_all_state(test_account, mock_device_key):
    async with dict_storage.DictStorage() as storage:
        address = test_account.address.lower()
        async with helpers.LocalSignerProvider(test_account) as provider:
            result = await account.setup_new_account(storage, provider)
        mkid = result["master_key_id"]

        package = await browser_packages.get_key_package_by_id(storage, address, mkid)
        assert package is not None
        assert await tab_state.get_current_master_key_id(storage, address) == mkid
        assert await protection.get_protection_type(storage, address) == {
            "type": "device_key"
        }
        assert await recovery.load_master_key_for_recovery(storage, mkid) is not None
        assert await tab_keys.get_tab_secret(storage) is not None
        assert await tab_keys.load_master_key_for_tab(storage, mkid) is not None
        assert session.is_session_active(address) is True
        assert tab_state.get_active_address() == address


@pytest.mark.asyncio
async def test_full_cycle_setup_exchange_encrypt_decrypt(test_account, test_account_b, mock_device_key):
    async with dict_storage.DictStorage() as storage:
        alice = test_account.address.lower()
        bob = test_account_b.address.lower()

        async with helpers.LocalSignerProvider(test_account) as provider_a:
            result_a = await account.setup_new_account(storage, provider_a)
        async with helpers.LocalSignerProvider(test_account_b) as provider_b:
            result_b = await account.setup_new_account(storage, provider_b)
        assert result_a["status"] == "ok"
        assert result_b["status"] == "ok"

        room_id = utils.get_dm_room_id(alice, bob)
        request = await exchange.build_key_exchange_request(
            storage, alice, bob, room_id
        )
        response = await exchange.handle_key_exchange_request(storage, request, bob)
        await exchange.handle_key_exchange_response(storage, response, alice)

        secret_a = await browser_secrets.derive_and_store_secret(storage, alice, bob)
        secret_b = await browser_secrets.derive_and_store_secret(storage, bob, alice)
        assert secret_a is not None
        assert secret_b is not None
        assert secret_a["shared_secret"] == secret_b["shared_secret"]

        aes_key = secret_a["aes_key"]
        plaintext = b"Hello, Bob!"
        nonce = crypto.generate_nonce()
        ciphertext = crypto.encrypt_message(aes_key, plaintext, nonce)
        decrypted = crypto.decrypt_message(secret_b["aes_key"], ciphertext, nonce)
        assert decrypted == plaintext


@pytest.mark.asyncio
async def test_shared_secret_between_two_users(test_account, test_account_b, mock_device_key):
    async with dict_storage.DictStorage() as storage:
        alice = test_account.address.lower()
        bob = test_account_b.address.lower()

        async with helpers.LocalSignerProvider(test_account) as provider_a:
            result_a = await account.setup_new_account(storage, provider_a)
        async with helpers.LocalSignerProvider(test_account_b) as provider_b:
            result_b = await account.setup_new_account(storage, provider_b)
        alice_mkid = result_a["master_key_id"]
        bob_mkid = result_b["master_key_id"]

        room_id = utils.get_dm_room_id(alice, bob)
        request = await exchange.build_key_exchange_request(
            storage, alice, bob, room_id
        )
        response = await exchange.handle_key_exchange_request(storage, request, bob)
        await exchange.handle_key_exchange_response(storage, response, alice)

        secret_a = await browser_secrets.derive_and_store_secret(storage, alice, bob)
        secret_b = await browser_secrets.derive_and_store_secret(storage, bob, alice)

        assert secret_a is not None
        assert secret_b is not None
        assert secret_a["shared_secret"] == secret_b["shared_secret"]
        assert secret_a["aes_key"] == secret_b["aes_key"]

        pair_a = browser_secrets.build_master_key_id_pair(alice_mkid, bob_mkid)
        pair_b = browser_secrets.build_master_key_id_pair(bob_mkid, alice_mkid)
        assert pair_a == pair_b

        cached = await browser_secrets.get_secret(pair_a)
        assert cached is not None
        assert cached["shared_secret"] == secret_a["shared_secret"]
        assert cached["aes_key"] == secret_a["aes_key"]


@pytest.mark.asyncio
async def test_setup_new_account_normalizes_address_to_lowercase(test_account, mock_device_key):
    async with dict_storage.DictStorage() as storage:

        class _ChecksumProvider(signing_provider.SignatureProvider):
            async def sign(
                self, message: str, description: str = ""
            ) -> tuple[str, bytes]:
                encoded = encode_defunct(text=message)
                signature = test_account.sign_message(encoded).signature
                return Web3.to_checksum_address(test_account.address), signature

        result = await account.setup_new_account(storage, _ChecksumProvider())

        mkid = result["master_key_id"]
        expected = test_account.address.lower()
        package = await browser_packages.get_key_package_by_id(storage, expected, mkid)
        assert package is not None
        assert package["eth_address"] == expected
