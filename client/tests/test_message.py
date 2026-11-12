"""Tests for client/protocol/message."""

# path: client/tests/test_message.py

# --- Imports ---

import base64
import pytest
from client import crypto
from client.keystore.browser import secrets as keystore_secrets
from client.keystore.memory import session
from client.protocol import message
from client.keystore.browser import packages as browser_packages

# --- Tests ---


def test_build_message_exists():
    assert hasattr(message, "build_message")
    assert callable(message.build_message)


def test_messaging_ready_provides_ready_state(messaging_ready):
    assert messaging_ready["alice"] == messaging_ready["alice"].lower()
    assert messaging_ready["bob"] == messaging_ready["bob"].lower()
    assert messaging_ready["room_id"].startswith("dm:")
    assert messaging_ready["alice_mkid"]
    assert messaging_ready["bob_mkid"]
    assert messaging_ready["alice_mkid"] != messaging_ready["bob_mkid"]


@pytest.mark.asyncio
async def test_build_message_returns_expected_fields(messaging_ready):
    result = await message.build_message(
        messaging_ready["storage"],
        messaging_ready["alice"],
        messaging_ready["bob"],
        messaging_ready["room_id"],
        "Hello, Bob!",
    )

    assert set(result.keys()) == {
        "room_id",
        "type",
        "content",
        "message_id",
        "content_hash",
        "signature",
        "sender_address",
        "sender_master_key_id",
        "master_key_id_pair",
        "is_encrypted",
    }


@pytest.mark.asyncio
async def test_build_message_produces_valid_encrypted_message(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    result = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")

    assert result["is_encrypted"] is True
    assert result["sender_address"] == alice
    assert result["sender_master_key_id"] == messaging_ready["alice_mkid"]

    expected_pair = keystore_secrets.build_master_key_id_pair(
        messaging_ready["alice_mkid"], messaging_ready["bob_mkid"]
    )
    assert result["master_key_id_pair"] == expected_pair

    secret = await keystore_secrets.get_secret(expected_pair)
    assert secret is not None

    message_id_bytes = base64.b64decode(result["message_id"])
    ciphertext = base64.b64decode(result["content"])
    content_hash_bytes = base64.b64decode(result["content_hash"])
    signature_bytes = base64.b64decode(result["signature"])

    decrypted = crypto.decrypt_message(
        secret["aes_key"], ciphertext, message_id_bytes[-12:]
    )
    assert decrypted == b"Hello, Bob!"

    expected_hash = crypto.compute_content_hash(message_id_bytes, decrypted)
    assert expected_hash == content_hash_bytes

    payload = crypto.build_sign_payload(
        alice,
        room_id,
        message_id_bytes,
        content_hash_bytes,
        result["type"],
        result["is_encrypted"],
    )

    alice_keys = session.get_session_keys(alice, messaging_ready["alice_mkid"])
    assert (
        crypto.verify_payload(alice_keys["ed25519_public"], payload, signature_bytes)
        is True
    )


def test_parse_message_exists():
    assert hasattr(message, "parse_message")
    assert callable(message.parse_message)


@pytest.mark.asyncio
async def test_parse_message_returns_decrypted_content(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    plaintext = "Hello, Bob!"
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, plaintext)

    inbound = await message.parse_message(storage, bob, outbound)

    assert inbound["status"] == "ok"
    assert inbound["room_id"] == room_id
    assert inbound["type"] == "text"
    assert inbound["content"] == plaintext
    assert inbound["sender_address"] == alice


@pytest.mark.asyncio
async def test_parse_message_returns_need_package_when_package_missing(
    messaging_ready,
):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    await browser_packages.clear_packages(storage, alice)

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "need_package"
    assert result["sender_address"] == alice
    assert result["sender_mkid"] == messaging_ready["alice_mkid"]


@pytest.mark.asyncio
async def test_parse_message_returns_invalid_for_bad_signature(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    outbound["signature"] = base64.b64encode(b"\x00" * 64).decode("ascii")

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "invalid"
    assert result["reason"] == "bad_signature"


@pytest.mark.asyncio
async def test_parse_message_returns_invalid_for_corrupted_ciphertext(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    outbound["content"] = base64.b64encode(b"\x00" * 48).decode("ascii")

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "invalid"
    assert result["reason"] == "decryption_failed"


@pytest.mark.asyncio
async def test_parse_message_returns_invalid_for_unsupported_type(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    outbound["type"] = "unknown_type"

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "invalid"
    assert result["reason"] == "unsupported_type"


@pytest.mark.asyncio
async def test_parse_message_returns_invalid_for_missing_fields(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    del outbound["sender_master_key_id"]

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "invalid"
    assert result["reason"] == "missing_fields"


@pytest.mark.asyncio
async def test_parse_message_returns_invalid_when_sender_mkid_not_in_pair(
    messaging_ready,
):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    outbound["master_key_id_pair"] = "fake_mkid_1:fake_mkid_2"

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "invalid"
    assert result["reason"] == "sender_mkid_not_in_pair"


@pytest.mark.asyncio
async def test_build_message_supports_unencrypted_content(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    plaintext = "Hello, Bob!"
    storage = messaging_ready["storage"]

    result = await message.build_message(
        storage, alice, bob, room_id, plaintext, encrypted=False
    )

    assert result["is_encrypted"] is False
    assert result["content"] == plaintext
    assert result["sender_address"] == alice
    assert result["sender_master_key_id"] == messaging_ready["alice_mkid"]


@pytest.mark.asyncio
async def test_parse_message_returns_ok_for_unencrypted(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    plaintext = "Hello, Bob!"
    storage = messaging_ready["storage"]

    outbound = await message.build_message(
        storage, alice, bob, room_id, plaintext, encrypted=False
    )
    assert outbound["is_encrypted"] is False

    inbound = await message.parse_message(storage, bob, outbound)

    assert inbound["status"] == "ok"
    assert inbound["content"] == plaintext
    assert inbound["sender_address"] == alice


@pytest.mark.asyncio
async def test_parse_message_rejects_is_encrypted_downgrade(messaging_ready):
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    storage = messaging_ready["storage"]

    outbound = await message.build_message(storage, alice, bob, room_id, "Hello, Bob!")
    assert outbound["is_encrypted"] is True

    outbound["is_encrypted"] = False

    result = await message.parse_message(storage, bob, outbound)

    assert result["status"] == "invalid"
    assert result["reason"] == "bad_signature"
