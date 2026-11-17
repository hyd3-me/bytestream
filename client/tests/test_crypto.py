"""Tests for client/crypto and client/keystore modules."""

# path: client/tests/test_crypto.py

# --- Imports ---

import base64
import json

import pytest
from web3 import Web3
from eth_account.messages import encode_defunct

from client import crypto, crypto_constants
from client.storage import dict_storage
from client.protocol import exchange as keystore_exchange
from client.protocol import package_ops
from client.keystore.browser import packages as browser_packages
from client.keystore.memory import session
from client.keystore.tab import tab_state
from client.keystore.browser import secrets as keystore_secrets
from client.tests import helpers

# --- Tests ---


def test_derive_master_key_exists():
    assert hasattr(crypto, "derive_master_key")
    assert callable(crypto.derive_master_key)


def test_derive_master_key_returns_32_bytes(test_account):
    message = encode_defunct(text=crypto_constants.FIXED_MESSAGE)
    signature = test_account.sign_message(message).signature

    key = crypto.derive_master_key(signature)

    assert isinstance(key, (bytes, bytearray))
    assert len(key) == 32


def test_derive_master_key_deterministic(test_account):
    message = encode_defunct(text=crypto_constants.FIXED_MESSAGE)
    signature = test_account.sign_message(message).signature

    key1 = crypto.derive_master_key(signature)
    key2 = crypto.derive_master_key(signature)

    assert key1 == key2


def test_derive_x25519_keypair_exists():
    assert hasattr(crypto, "derive_x25519_keypair")
    assert callable(crypto.derive_x25519_keypair)


def test_derive_x25519_keypair_deterministic():
    master_key = b"\x01" * 32

    priv1, pub1 = crypto.derive_x25519_keypair(master_key)
    priv2, pub2 = crypto.derive_x25519_keypair(master_key)

    assert priv1.private_bytes_raw() == priv2.private_bytes_raw()
    assert pub1.public_bytes_raw() == pub2.public_bytes_raw()


def test_derive_ed25519_keypair_exists():
    assert hasattr(crypto, "derive_ed25519_keypair")
    assert callable(crypto.derive_ed25519_keypair)


def test_derive_ed25519_keypair_deterministic():
    master_key = b"\x02" * 32

    priv1, pub1 = crypto.derive_ed25519_keypair(master_key)
    priv2, pub2 = crypto.derive_ed25519_keypair(master_key)

    assert priv1.private_bytes_raw() == priv2.private_bytes_raw()
    assert pub1.public_bytes_raw() == pub2.public_bytes_raw()


def test_compute_shared_secret_exists():
    assert hasattr(crypto, "compute_shared_secret")
    assert callable(crypto.compute_shared_secret)


def test_compute_shared_secret_symmetric(x25519_keypair_a, x25519_keypair_b):
    alice_priv, alice_pub = x25519_keypair_a
    bob_priv, bob_pub = x25519_keypair_b

    secret_alice = crypto.compute_shared_secret(alice_priv, bob_pub)
    secret_bob = crypto.compute_shared_secret(bob_priv, alice_pub)

    assert isinstance(secret_alice, bytes)
    assert len(secret_alice) == 32
    assert secret_alice == secret_bob


def test_encrypt_message_exists():
    assert hasattr(crypto, "encrypt_message")
    assert callable(crypto.encrypt_message)


def test_decrypt_message_exists():
    assert hasattr(crypto, "decrypt_message")
    assert callable(crypto.decrypt_message)


def test_encrypt_message_returns_ciphertext():
    key = b"\x11" * 32
    plaintext = b"Hello, Bob!"
    nonce = b"\x22" * 12

    ciphertext = crypto.encrypt_message(key, plaintext, nonce)

    assert isinstance(ciphertext, bytes)
    assert ciphertext != plaintext


def test_decrypt_message_returns_plaintext():
    key = b"\x11" * 32
    plaintext = b"Hello, Bob!"
    nonce = b"\x22" * 12

    ciphertext = crypto.encrypt_message(key, plaintext, nonce)
    decrypted = crypto.decrypt_message(key, ciphertext, nonce)

    assert decrypted == plaintext


def test_generate_timestamp_exists():
    assert hasattr(crypto, "generate_timestamp")
    assert callable(crypto.generate_timestamp)


def test_generate_timestamp_returns_positive_int():
    ts = crypto.generate_timestamp()

    assert isinstance(ts, int)
    assert ts > 0


def test_generate_nonce_exists():
    assert hasattr(crypto, "generate_nonce")
    assert callable(crypto.generate_nonce)


def test_generate_nonce_returns_12_bytes_unique():
    nonce1 = crypto.generate_nonce()
    nonce2 = crypto.generate_nonce()

    assert isinstance(nonce1, bytes)
    assert len(nonce1) == 12
    assert nonce1 != nonce2


def test_build_message_id_exists():
    assert hasattr(crypto, "build_message_id")
    assert callable(crypto.build_message_id)


def test_build_message_id_returns_20_bytes_with_timestamp_and_nonce():
    timestamp = 1000
    nonce = b"\x01" * 12

    message_id = crypto.build_message_id(timestamp, nonce)

    assert isinstance(message_id, bytes)
    assert len(message_id) == 20
    assert message_id[:8] == timestamp.to_bytes(8, "big")
    assert message_id[8:] == nonce


def test_compute_content_hash_exists():
    assert hasattr(crypto, "compute_content_hash")
    assert callable(crypto.compute_content_hash)


def test_compute_content_hash_deterministic():
    message_id = b"\x01" * 20
    content = b"Hello, Bob!"

    hash1 = crypto.compute_content_hash(message_id, content)
    hash2 = crypto.compute_content_hash(message_id, content)

    assert isinstance(hash1, bytes)
    assert len(hash1) == 32
    assert hash1 == hash2


def test_compute_content_hash_different_content_hashes():
    message_id = b"\x01" * 20
    content1 = b"Hello"
    content2 = b"Hell0"

    hash1 = crypto.compute_content_hash(message_id, content1)
    hash2 = crypto.compute_content_hash(message_id, content2)

    assert hash1 != hash2


def test_build_sign_payload_exists():
    assert hasattr(crypto, "build_sign_payload")
    assert callable(crypto.build_sign_payload)


def test_build_sign_payload_concatenates_fields_correctly():
    sender_address = "0xabc"
    room_id = "dm:0xaaa:0xbbb"
    message_id = b"\x01" * 20
    content_hash = b"\x02" * 32
    content_type = "text"
    is_encrypted = True

    payload = crypto.build_sign_payload(
        sender_address,
        room_id,
        message_id,
        content_hash,
        content_type,
        is_encrypted,
    )

    assert payload == (
        sender_address.encode()
        + room_id.encode()
        + message_id
        + content_hash
        + content_type.encode()
        + b"\x01"
    )


def test_build_sign_payload_encodes_unencrypted_flag_as_zero():
    payload = crypto.build_sign_payload(
        "0xabc", "dm:0xaaa:0xbbb", b"\x01" * 20, b"\x02" * 32, "text", False
    )

    assert payload[-1:] == b"\x00"


def test_sign_payload_exists():
    assert hasattr(crypto, "sign_payload")
    assert callable(crypto.sign_payload)


def test_sign_payload_returns_64_bytes_deterministic(ed25519_keypair):
    private_key, _ = ed25519_keypair
    payload = b"test payload"

    sig1 = crypto.sign_payload(private_key, payload)
    sig2 = crypto.sign_payload(private_key, payload)

    assert isinstance(sig1, bytes)
    assert len(sig1) == 64
    assert sig1 == sig2


def test_verify_payload_exists():
    assert hasattr(crypto, "verify_payload")
    assert callable(crypto.verify_payload)


def test_verify_payload_accepts_valid_signature(ed25519_keypair):
    private_key, public_key = ed25519_keypair
    payload = b"valid payload"
    signature = crypto.sign_payload(private_key, payload)

    assert crypto.verify_payload(public_key, payload, signature) is True


def test_verify_payload_rejects_invalid_signature(ed25519_keypair):
    _, public_key = ed25519_keypair
    payload = b"important payload"
    bad_signature = b"\x00" * 64

    assert crypto.verify_payload(public_key, payload, bad_signature) is False


def test_full_sign_verify_payload_cycle(ed25519_keypair):
    private_key, public_key = ed25519_keypair

    sender_address = "0xabc"
    room_id = "dm:0xaaa:0xbbb"
    timestamp = crypto.generate_timestamp()
    nonce = crypto.generate_nonce()
    message_id = crypto.build_message_id(timestamp, nonce)

    content = b"Hello, Bob!"
    content_hash = crypto.compute_content_hash(message_id, content)

    payload = crypto.build_sign_payload(
        sender_address,
        room_id,
        message_id,
        content_hash,
        "text",
        True,
    )
    signature = crypto.sign_payload(private_key, payload)

    assert crypto.verify_payload(public_key, payload, signature) is True


def test_derive_aes_key_exists():
    assert hasattr(crypto, "derive_aes_key")
    assert callable(crypto.derive_aes_key)


def test_derive_aes_key_returns_32_bytes_deterministic():
    shared_secret = b"\x09" * 32

    key1 = crypto.derive_aes_key(shared_secret)
    key2 = crypto.derive_aes_key(shared_secret)

    assert isinstance(key1, bytes)
    assert len(key1) == 32
    assert key1 == key2


def test_full_encryption_cycle_with_derived_key():
    master_key_a = b"\x0a" * 32
    master_key_b = b"\x0b" * 32

    alice_priv, alice_pub = crypto.derive_x25519_keypair(master_key_a)
    bob_priv, bob_pub = crypto.derive_x25519_keypair(master_key_b)

    shared_alice = crypto.compute_shared_secret(alice_priv, bob_pub)
    shared_bob = crypto.compute_shared_secret(bob_priv, alice_pub)

    aes_key = crypto.derive_aes_key(shared_alice)

    plaintext = b"Hello, Bob! This is encrypted."
    nonce = crypto.generate_nonce()
    ciphertext = crypto.encrypt_message(aes_key, plaintext, nonce)

    decrypted = crypto.decrypt_message(aes_key, ciphertext, nonce)

    assert decrypted == plaintext


def test_build_key_package_exists():
    assert hasattr(package_ops, "build_key_package")
    assert callable(package_ops.build_key_package)


def test_build_key_package_returns_base_package_without_signature(
    x25519_keypair, ed25519_keypair
):
    _, x_pub = x25519_keypair
    _, e_pub = ed25519_keypair
    address = "0xabc"

    package = package_ops.build_key_package(address, x_pub, e_pub)

    assert set(package.keys()) == {
        "eth_address",
        "x25519_public_key",
        "ed25519_public_key",
        "master_key_id",
    }
    assert package["eth_address"] == address
    assert package["x25519_public_key"] == base64.b64encode(
        x_pub.public_bytes_raw()
    ).decode("ascii")
    assert package["ed25519_public_key"] == base64.b64encode(
        e_pub.public_bytes_raw()
    ).decode("ascii")
    expected_mkid = crypto.compute_master_key_id(x_pub, e_pub)
    assert package["master_key_id"] == base64.b64encode(expected_mkid).decode("ascii")
    assert "eth_signature" not in package


def test_build_canonical_returns_sorted_json_without_whitespace():
    base = {"b": 2, "a": 1, "c": "x"}

    canonical = package_ops.build_canonical(base)

    assert isinstance(canonical, str)
    assert canonical == '{"a":1,"b":2,"c":"x"}'


def test_attach_signature_adds_eth_signature():
    base = {"eth_address": "0xaaa", "master_key_id": "abc"}
    signature_bytes = b"\x01\x02\x03"

    signed = package_ops.attach_signature(base, signature_bytes)

    assert signed["eth_address"] == "0xaaa"
    assert signed["master_key_id"] == "abc"
    assert signed["eth_signature"] == "AQID"


def test_verify_key_package_exists():
    assert hasattr(package_ops, "verify_key_package")
    assert callable(package_ops.verify_key_package)


@pytest.mark.asyncio
async def test_verify_key_package_accepts_valid_package(
    test_account, x25519_keypair, ed25519_keypair
):
    _, x_pub = x25519_keypair
    _, e_pub = ed25519_keypair

    base_package = package_ops.build_key_package(
        test_account.address.lower(),
        x_pub,
        e_pub,
    )

    signed_package = await helpers.sign_package(test_account, base_package)

    assert package_ops.verify_key_package(signed_package) is True


@pytest.mark.asyncio
async def test_verify_key_package_rejects_tampered_address(
    test_account, x25519_keypair, ed25519_keypair
):
    _, x_pub = x25519_keypair
    _, e_pub = ed25519_keypair

    base_package = package_ops.build_key_package(
        test_account.address.lower(),
        x_pub,
        e_pub,
    )
    signed_package = await helpers.sign_package(test_account, base_package)

    tampered = dict(signed_package)
    tampered["eth_address"] = "0xdeadbeef"

    assert package_ops.verify_key_package(tampered) is False


def test_store_key_package_exists():
    assert hasattr(browser_packages, "store_key_package")
    assert callable(browser_packages.store_key_package)


def test_get_current_key_package_exists():
    assert hasattr(tab_state, "get_current_key_package")
    assert callable(tab_state.get_current_key_package)


def test_clear_packages_exists():
    assert hasattr(browser_packages, "clear_packages")
    assert callable(browser_packages.clear_packages)


@pytest.mark.asyncio
async def test_clear_packages_removes_packages(test_account, signed_package):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package)
        await browser_packages.clear_packages(storage, test_account.address.lower())
        assert (
            await browser_packages.get_key_package_by_id(
                storage, test_account.address.lower(), signed_package["master_key_id"]
            )
            is None
        )


@pytest.mark.asyncio
async def test_store_key_package_stores_by_address_and_id(test_account, signed_package):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package)
        retrieved = await browser_packages.get_key_package_by_id(
            storage, test_account.address.lower(), signed_package["master_key_id"]
        )
        assert retrieved == signed_package


@pytest.mark.asyncio
async def test_store_key_package_does_not_set_current(test_account, signed_package):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package)
        with pytest.raises(ValueError):
            await tab_state.get_current_key_package(
                storage, test_account.address.lower()
            )


def test_load_x25519_public_key_exists():
    assert hasattr(crypto, "load_x25519_public_key")
    assert callable(crypto.load_x25519_public_key)


def test_load_x25519_public_key_roundtrip(x25519_keypair_a):
    _, x_pub = x25519_keypair_a
    encoded = base64.b64encode(x_pub.public_bytes_raw()).decode("ascii")

    loaded = crypto.load_x25519_public_key(encoded)

    assert loaded.public_bytes_raw() == x_pub.public_bytes_raw()


def test_get_peer_key_package_exists():
    assert hasattr(browser_packages, "get_peer_key_package")
    assert callable(browser_packages.get_peer_key_package)


@pytest.mark.asyncio
async def test_get_peer_key_package_returns_latest(test_account, signed_package):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package)
        result = await browser_packages.get_peer_key_package(
            storage, test_account.address.lower()
        )
        assert result == signed_package


@pytest.mark.asyncio
async def test_get_peer_key_package_returns_none_when_empty(test_account):
    async with dict_storage.DictStorage() as storage:
        assert (
            await browser_packages.get_peer_key_package(
                storage, test_account.address.lower()
            )
            is None
        )


def test_ensure_peer_key_package_exists():
    assert hasattr(keystore_exchange, "ensure_peer_key_package")
    assert callable(keystore_exchange.ensure_peer_key_package)


@pytest.mark.asyncio
async def test_ensure_peer_key_package_returns_cached_package(
    test_account, test_account_b, signed_package_b
):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package_b)
        result = await keystore_exchange.ensure_peer_key_package(
            storage, test_account.address.lower(), test_account_b.address.lower()
        )
        assert result["action"] == "use_cached"
        assert result["package"] == signed_package_b


def test_build_key_exchange_request_exists():
    assert hasattr(keystore_exchange, "build_key_exchange_request")
    assert callable(keystore_exchange.build_key_exchange_request)


@pytest.mark.asyncio
async def test_build_key_exchange_request_returns_message_with_own_package(
    test_account, test_account_b, signed_package
):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package)
        await tab_state.set_current_master_key_id(
            storage, test_account.address.lower(), signed_package["master_key_id"]
        )

        room_id = "dm:0xaaa:0xbbb"

        message = await keystore_exchange.build_key_exchange_request(
            storage,
            test_account.address.lower(),
            test_account_b.address.lower(),
            room_id,
        )

        assert set(message.keys()) == {
            "type",
            "request_id",
            "sender_address",
            "room_id",
            "requested_master_key_id",
            "sender_package",
        }
        assert message["type"] == "key_exchange_request"
        assert message["sender_address"] == test_account.address.lower()
        assert message["room_id"] == room_id
        assert message["requested_master_key_id"] == "current"
        assert message["request_id"]
        assert message["sender_package"] == signed_package


def test_handle_key_exchange_request_exists():
    assert hasattr(keystore_exchange, "handle_key_exchange_request")
    assert callable(keystore_exchange.handle_key_exchange_request)


@pytest.mark.asyncio
async def test_handle_key_exchange_request_stores_sender_package_and_returns_response(
    test_account, test_account_b, signed_package, signed_package_b
):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package)
        await tab_state.set_current_master_key_id(
            storage, test_account.address.lower(), signed_package["master_key_id"]
        )

        message = {
            "type": "key_exchange_request",
            "request_id": "dGVzdF9yZXF1ZXN0X2lk",
            "sender_address": test_account_b.address.lower(),
            "requested_master_key_id": "current",
            "sender_package": signed_package_b,
        }

        response = await keystore_exchange.handle_key_exchange_request(
            storage, message, test_account.address.lower()
        )

        assert response["type"] == "key_exchange_response"
        assert response["request_id"] == message["request_id"]
        assert response["sender_address"] == test_account.address.lower()
        assert response["package"] == signed_package

        stored = await browser_packages.get_key_package_by_id(
            storage, test_account_b.address.lower(), signed_package_b["master_key_id"]
        )
        assert stored == signed_package_b


def test_handle_key_exchange_response_exists():
    assert hasattr(keystore_exchange, "handle_key_exchange_response")
    assert callable(keystore_exchange.handle_key_exchange_response)


@pytest.mark.asyncio
async def test_handle_key_exchange_response_stores_peer_package(
    test_account, test_account_b, signed_package
):
    async with dict_storage.DictStorage() as storage:
        response = {
            "type": "key_exchange_response",
            "request_id": "dGVzdF9yZXF1ZXN0X2lk",
            "sender_address": test_account.address.lower(),
            "package": signed_package,
        }

        result = await keystore_exchange.handle_key_exchange_response(
            storage, response, test_account_b.address.lower()
        )

        assert result == signed_package

        stored = await browser_packages.get_key_package_by_id(
            storage, test_account.address.lower(), signed_package["master_key_id"]
        )
        assert stored == signed_package


def test_derive_and_store_secret_exists():
    assert hasattr(keystore_secrets, "derive_and_store_secret")
    assert callable(keystore_secrets.derive_and_store_secret)


def test_compute_master_key_id_exists():
    assert hasattr(crypto, "compute_master_key_id")
    assert callable(crypto.compute_master_key_id)


def test_compute_master_key_id_deterministic(x25519_keypair_a, ed25519_keypair_a):
    _, x_pub = x25519_keypair_a
    _, e_pub = ed25519_keypair_a

    id1 = crypto.compute_master_key_id(x_pub, e_pub)
    id2 = crypto.compute_master_key_id(x_pub, e_pub)

    assert isinstance(id1, bytes)
    assert len(id1) == 32
    assert id1 == id2


@pytest.mark.asyncio
async def test_derive_and_store_secret_stores_and_returns_secret(
    test_account,
    test_account_b,
    master_key_a,
    signed_package,
    signed_package_b,
    x25519_keypair_a,
    x25519_keypair_b,
):
    async with dict_storage.DictStorage() as storage:
        own = test_account.address.lower()
        peer = test_account_b.address.lower()
        own_mkid = signed_package["master_key_id"]
        peer_mkid = signed_package_b["master_key_id"]

        await browser_packages.store_key_package(storage, signed_package)
        await browser_packages.store_key_package(storage, signed_package_b)
        await tab_state.set_current_master_key_id(storage, own, own_mkid)
        session.unlock_session(own, own_mkid, bytearray(master_key_a))

        result = await keystore_secrets.derive_and_store_secret(storage, own, peer)

        assert result is not None
        assert "shared_secret" in result
        assert "aes_key" in result

        pair = keystore_secrets.build_master_key_id_pair(own_mkid, peer_mkid)
        assert await keystore_secrets.get_secret(pair) == result

        alice_priv, _ = x25519_keypair_a
        _, bob_pub = x25519_keypair_b
        expected = crypto.compute_shared_secret(alice_priv, bob_pub)
        assert result["shared_secret"] == expected


@pytest.mark.asyncio
async def test_derive_and_store_secret_with_explicit_peer_mkid(
    test_account,
    test_account_b,
    master_key_a,
    signed_package,
    signed_package_b,
    x25519_keypair_a,
    x25519_keypair_b,
):
    async with dict_storage.DictStorage() as storage:
        own = test_account.address.lower()
        peer = test_account_b.address.lower()
        own_mkid = signed_package["master_key_id"]
        peer_mkid = signed_package_b["master_key_id"]

        await browser_packages.store_key_package(storage, signed_package)
        await browser_packages.store_key_package(storage, signed_package_b)
        await tab_state.set_current_master_key_id(storage, own, own_mkid)
        session.unlock_session(own, own_mkid, bytearray(master_key_a))

        result = await keystore_secrets.derive_and_store_secret(
            storage, own, peer, peer_mkid=peer_mkid
        )

        assert result is not None

        pair = keystore_secrets.build_master_key_id_pair(own_mkid, peer_mkid)
        assert await keystore_secrets.get_secret(pair) == result

    alice_priv, _ = x25519_keypair_a
    _, bob_pub = x25519_keypair_b
    expected = crypto.compute_shared_secret(alice_priv, bob_pub)
    assert result["shared_secret"] == expected


@pytest.mark.asyncio
async def test_derive_and_store_secret_returns_none_without_session(
    test_account, test_account_b, signed_package, signed_package_b
):
    async with dict_storage.DictStorage() as storage:
        own = test_account.address.lower()
        peer = test_account_b.address.lower()
        own_mkid = signed_package["master_key_id"]

        await browser_packages.store_key_package(storage, signed_package)
        await browser_packages.store_key_package(storage, signed_package_b)
        await tab_state.set_current_master_key_id(storage, own, own_mkid)

        result = await keystore_secrets.derive_and_store_secret(storage, own, peer)

        assert result is None


@pytest.mark.asyncio
async def test_derive_and_store_secret_returns_none_without_own_package(
    test_account, test_account_b, signed_package_b
):
    async with dict_storage.DictStorage() as storage:
        own = test_account.address.lower()
        peer = test_account_b.address.lower()
        fake_mkid = "missing_mkid"

        await browser_packages.store_key_package(storage, signed_package_b)
        await tab_state.set_current_master_key_id(storage, own, fake_mkid)

        result = await keystore_secrets.derive_and_store_secret(storage, own, peer)

        assert result is None


@pytest.mark.asyncio
async def test_derive_and_store_secret_returns_none_without_peer_package(
    test_account, test_account_b, master_key_a, signed_package
):
    async with dict_storage.DictStorage() as storage:
        own = test_account.address.lower()
        peer = test_account_b.address.lower()
        own_mkid = signed_package["master_key_id"]

        await browser_packages.store_key_package(storage, signed_package)
        await tab_state.set_current_master_key_id(storage, own, own_mkid)
        session.unlock_session(own, own_mkid, bytearray(master_key_a))

        result = await keystore_secrets.derive_and_store_secret(storage, own, peer)

        assert result is None


@pytest.mark.asyncio
async def test_ensure_peer_key_package_normalizes_peer_address(
    test_account_b, signed_package_b
):
    async with dict_storage.DictStorage() as storage:
        await browser_packages.store_key_package(storage, signed_package_b)
        checksum_peer = Web3.to_checksum_address(test_account_b.address.lower())

        result = await keystore_exchange.ensure_peer_key_package(
            storage, "0xaaa", checksum_peer
        )

        assert result is not None
        assert (
            result["package"]["eth_address"] == test_account_b.address.lower().lower()
        )


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_checksum_sender(
    test_account, test_account_b, x25519_keypair_b, ed25519_keypair_b
):
    checksum_sender = Web3.to_checksum_address(test_account_b.address)

    _, x_pub = x25519_keypair_b
    _, e_pub = ed25519_keypair_b
    base = package_ops.build_key_package(checksum_sender, x_pub, e_pub)
    checksum_package = await helpers.sign_package(test_account_b, base)

    message = {
        "type": "key_exchange_request",
        "request_id": "test",
        "sender_address": checksum_sender,
        "requested_master_key_id": "current",
        "sender_package": checksum_package,
    }

    async with dict_storage.DictStorage() as storage:
        result = await keystore_exchange.handle_key_exchange_request(
            storage, message, test_account.address.lower()
        )

    assert result == {}


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_checksum_sender(
    test_account, test_account_b, x25519_keypair_a, ed25519_keypair_a
):
    checksum_sender = Web3.to_checksum_address(test_account.address)
    assert checksum_sender != checksum_sender.lower()

    _, x_pub = x25519_keypair_a
    _, e_pub = ed25519_keypair_a
    base = package_ops.build_key_package(checksum_sender, x_pub, e_pub)
    checksum_package = await helpers.sign_package(test_account, base)

    response = {
        "type": "key_exchange_response",
        "request_id": "test",
        "sender_address": checksum_sender,
        "package": checksum_package,
    }

    async with dict_storage.DictStorage() as storage:
        result = await keystore_exchange.handle_key_exchange_response(
            storage, response, test_account_b.address.lower()
        )

    assert result is None


def test_load_ed25519_public_key_exists():
    assert hasattr(crypto, "load_ed25519_public_key")
    assert callable(crypto.load_ed25519_public_key)


def test_load_ed25519_public_key_roundtrip(ed25519_keypair_a):
    _, e_pub = ed25519_keypair_a
    encoded = base64.b64encode(e_pub.public_bytes_raw()).decode("ascii")

    loaded = crypto.load_ed25519_public_key(encoded)

    assert loaded.public_bytes_raw() == e_pub.public_bytes_raw()
