"""Integration tests for auth and room lifecycle over Socket.IO."""

# path: backend/tests/integration/test_room_cycle.py

# --- Imports ---

import asyncio

import pytest

from app.room import crud, redis_utils, utils


# --- Tests ---


@pytest.mark.asyncio
async def test_auth_client_factory_connects(auth_client_factory, test_account):
    sio = await auth_client_factory(test_account)

    assert sio.connected is True

    await sio.disconnect()


@pytest.mark.asyncio
async def test_full_room_cycle(
    auth_client_factory, test_account, test_account_b, async_db, redis_client
):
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

        await sio_a.emit(
            "create_room_request", {"target_address": test_account_b.address.lower()}
        )
        await asyncio.wait_for(invitation_event.wait(), timeout=5)

        assert invitation_data["from"] == test_account.address.lower()
        request_id = invitation_data["request_id"]

        room_ready_a = asyncio.Event()
        room_ready_b = asyncio.Event()
        room_id_holder = {}

        @sio_a.on("room_ready")
        async def _ready_a(data):
            room_id_holder["room_id"] = data["room_id"]
            room_ready_a.set()

        @sio_b.on("room_ready")
        async def _ready_b(data):
            room_id_holder["room_id"] = data["room_id"]
            room_ready_b.set()

        await sio_b.emit(
            "respond_to_room_request",
            {"request_id": request_id, "action": "accept"},
        )
        await asyncio.wait_for(room_ready_a.wait(), timeout=5)
        await asyncio.wait_for(room_ready_b.wait(), timeout=5)

        room_id = room_id_holder["room_id"]
        assert room_id == utils.get_dm_room_id(
            test_account.address.lower(), test_account_b.address.lower()
        )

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

        room = await crud.get_room(async_db, room_id)
        assert room is not None
        assert room["user1"] == test_account.address.lower()
        assert room["user2"] == test_account_b.address.lower()

        request_key = redis_utils.get_room_request_key(request_id)
        assert await redis_client.exists(request_key) == 0

    finally:
        await sio_a.disconnect()
        await sio_b.disconnect()


@pytest.mark.asyncio
async def test_send_message_routes_to_room_participants(
    auth_client_factory, test_account, test_account_b, async_db
):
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

        await sio_a.emit(
            "create_room_request", {"target_address": test_account_b.address.lower()}
        )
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

        received_by_b = asyncio.Event()
        received_payload = {}

        @sio_b.on("new_message")
        async def _new_message(data):
            received_payload.update(data)
            received_by_b.set()

        outbound = {
            "room_id": room_id,
            "sender_address": test_account.address.lower(),
            "type": "text",
            "content": "opaque-blob",
            "is_encrypted": True,
        }

        await sio_a.emit("send_message", outbound)
        await asyncio.wait_for(received_by_b.wait(), timeout=5)

        assert received_payload == outbound

    finally:
        await sio_a.disconnect()
        await sio_b.disconnect()
