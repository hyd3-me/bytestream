"""End-to-end integration test: encrypted message over WebSocket."""

# path: backend/tests/integration/test_message_e2e.py

# --- Imports ---

import asyncio
import base64

import pytest

from client import utils
from client.keystore import account
from client.keystore.browser import secrets as browser_secrets
from client.protocol import exchange, message
from client.tests import helpers
from client.storage import dict_storage

# --- Tests ---


@pytest.mark.asyncio
async def test_full_message_cycle_over_websocket(
    auth_client_factory, test_account, test_account_b, async_db
):
    storage = dict_storage.DictStorage()
    alice = test_account.address.lower()
    bob = test_account_b.address.lower()

    async with helpers.LocalSignerProvider(test_account) as provider_a:
        await account.setup_new_account(storage, provider_a)
    async with helpers.LocalSignerProvider(test_account_b) as provider_b:
        await account.setup_new_account(storage, provider_b)

    room_id = utils.get_dm_room_id(alice, bob)
    request = await exchange.build_key_exchange_request(storage, alice, bob, room_id)
    response = await exchange.handle_key_exchange_request(storage, request, bob)
    await exchange.handle_key_exchange_response(storage, response, alice)

    await browser_secrets.derive_and_store_secret(storage, alice, bob)
    await browser_secrets.derive_and_store_secret(storage, bob, alice)

    sio_a = await auth_client_factory(test_account)
    sio_b = await auth_client_factory(test_account_b)

    try:
        init_a = asyncio.Event()
        init_b = asyncio.Event()

        @sio_a.on("session_initialized")
        async def _init_a():
            init_a.set()

        @sio_b.on("session_initialized")
        async def _init_b():
            init_b.set()

        await sio_a.emit("init_session")
        await sio_b.emit("init_session")
        await asyncio.wait_for(init_a.wait(), timeout=5)
        await asyncio.wait_for(init_b.wait(), timeout=5)

        invitation_event = asyncio.Event()
        invitation_data = {}

        @sio_b.on("room_invitation")
        async def _invitation(data):
            invitation_data.update(data)
            invitation_event.set()

        await sio_a.emit("create_room_request", {"target_address": bob})
        await asyncio.wait_for(invitation_event.wait(), timeout=5)

        room_ready_a = asyncio.Event()
        room_ready_b = asyncio.Event()
        room_holder = {}

        @sio_a.on("room_ready")
        async def _ready_a(data):
            room_holder["room_id"] = data["room_id"]
            room_ready_a.set()

        @sio_b.on("room_ready")
        async def _ready_b(data):
            room_holder["room_id"] = data["room_id"]
            room_ready_b.set()

        await sio_b.emit(
            "respond_to_room_request",
            {"request_id": invitation_data["request_id"], "action": "accept"},
        )
        await asyncio.wait_for(room_ready_a.wait(), timeout=5)
        await asyncio.wait_for(room_ready_b.wait(), timeout=5)

        room_id = room_holder["room_id"]

        joined_a = asyncio.Event()
        joined_b = asyncio.Event()

        @sio_a.on("joined_room")
        async def _joined_a(data):
            joined_a.set()

        @sio_b.on("joined_room")
        async def _joined_b(data):
            joined_b.set()

        await sio_a.emit("join_room", {"room_id": room_id})
        await sio_b.emit("join_room", {"room_id": room_id})
        await asyncio.wait_for(joined_a.wait(), timeout=5)
        await asyncio.wait_for(joined_b.wait(), timeout=5)

        plaintext = "Hello, Bob! This is the full crypto cycle."
        outbound = await message.build_message(storage, alice, bob, room_id, plaintext)
        assert outbound["is_encrypted"] is True
        assert outbound["sender_address"] == alice

        ciphertext_bytes = base64.b64decode(outbound["content"])
        assert ciphertext_bytes != plaintext.encode("utf-8")

        received_by_b = asyncio.Event()
        received_payload = {}

        @sio_b.on("new_message")
        async def _new_message(data):
            received_payload.update(data)
            received_by_b.set()

        await sio_a.emit("send_message", outbound)
        await asyncio.wait_for(received_by_b.wait(), timeout=5)

        parsed = await message.parse_message(storage, bob, received_payload)

        assert parsed["status"] == "ok"
        assert parsed["room_id"] == room_id
        assert parsed["type"] == "text"
        assert parsed["content"] == plaintext
        assert parsed["sender_address"] == alice

    finally:
        await sio_a.disconnect()
        await sio_b.disconnect()
