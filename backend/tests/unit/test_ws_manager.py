"""Unit tests for SocketIOManager room handlers."""

# path: backend/tests/unit/test_ws_manager.py

# --- Imports ---

import pytest
import pytest_asyncio

from app.ws import manager
from app.room import utils, redis_utils


class FakeAsyncContextManager:
    async def __aenter__(self):
        return None

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


# --- Fixtures ---


@pytest_asyncio.fixture
async def decline_setup(mocker):
    sid = "test_sid"
    data = {"request_id": "req123", "action": "decline"}
    address = "0xbbb"
    request_info = {"from": "0xaaa", "to": address}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_get_room_request = mocker.patch(
        "app.room.redis_utils.get_room_request", return_value=request_info
    )
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_create_room = mocker.patch("app.room.crud.create_room")

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    return {
        "mock_get_room_request": mock_get_room_request,
        "mock_delete_room_request": mock_delete_room_request,
        "mock_emit": mock_emit,
        "mock_create_room": mock_create_room,
        "result": result,
    }


# --- Tests ---


def test_create_room_request_handler_is_registered():
    handlers = manager.ws_manager.sio.handlers["/"]
    assert "create_room_request" in handlers
    assert callable(handlers["create_room_request"])


@pytest.mark.asyncio
async def test_create_room_request_handler_calls_handle(mocker):
    handler = manager.ws_manager.sio.handlers["/"]["create_room_request"]
    mock_handle = mocker.patch.object(manager.ws_manager, "handle_create_room_request")

    sid = "test_sid"
    data = {"target_address": "0x123"}
    await handler(sid, data)

    mock_handle.assert_awaited_once_with(sid, data)


def test_handle_respond_to_room_request_exists():
    assert hasattr(manager.ws_manager, "handle_respond_to_room_request")
    assert callable(manager.ws_manager.handle_respond_to_room_request)


def test_respond_to_room_request_handler_is_registered():
    handlers = manager.ws_manager.sio.handlers["/"]
    assert "respond_to_room_request" in handlers
    assert callable(handlers["respond_to_room_request"])


@pytest.mark.asyncio
async def test_respond_to_room_request_handler_calls_handle(mocker):
    handler = manager.ws_manager.sio.handlers["/"]["respond_to_room_request"]
    mock_handle = mocker.patch.object(
        manager.ws_manager, "handle_respond_to_room_request"
    )

    sid = "test_sid"
    data = {"request_id": "abc", "action": "accept"}
    await handler(sid, data)

    mock_handle.assert_awaited_once_with(sid, data)


@pytest.mark.asyncio
async def test_decline_gets_room_request_from_redis(decline_setup):
    mock_get = decline_setup["mock_get_room_request"]
    mock_get.assert_awaited_once()
    call_args = mock_get.call_args
    assert call_args.args[1] == "req123"


@pytest.mark.asyncio
async def test_decline_does_not_create_room(decline_setup):
    decline_setup["mock_create_room"].assert_not_called()


@pytest.mark.asyncio
async def test_decline_deletes_room_request(decline_setup):
    mock_delete = decline_setup["mock_delete_room_request"]
    mock_delete.assert_awaited_once()
    call_args = mock_delete.call_args
    assert call_args.args[1] == "req123"


@pytest.mark.asyncio
async def test_decline_emits_room_declined_to_requester(decline_setup):
    mock_emit = decline_setup["mock_emit"]
    mock_emit.assert_awaited_once()
    call_args = mock_emit.call_args
    assert call_args.args[0] == "room_declined"
    assert call_args.kwargs["room"] == redis_utils.get_personal_room_key("0xaaa")


@pytest_asyncio.fixture
async def accept_setup(mocker):
    sid = "test_sid"
    data = {"request_id": "req123", "action": "accept"}
    address_a = "0xaaa"
    address_b = "0xbbb"
    request_info = {"from": address_a, "to": address_b}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address_b}
    )
    mock_get_room_request = mocker.patch(
        "app.room.redis_utils.get_room_request", return_value=request_info
    )
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_enter_room = mocker.patch.object(manager.ws_manager.sio, "enter_room")
    mock_create_room = mocker.patch("app.room.crud.create_room")
    mock_get_conn = mocker.patch(
        "app.core.database.db_manager.get_conn", return_value=mocker.AsyncMock()
    )

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    return {
        "mock_get_room_request": mock_get_room_request,
        "mock_delete_room_request": mock_delete_room_request,
        "mock_emit": mock_emit,
        "mock_enter_room": mock_enter_room,
        "mock_create_room": mock_create_room,
        "address_a": address_a,
        "address_b": address_b,
        "sid": sid,
        "result": result,
    }


@pytest.mark.asyncio
async def test_accept_creates_room_with_correct_id_and_addresses(accept_setup, mocker):
    mock_create = accept_setup["mock_create_room"]
    address_a = accept_setup["address_a"]
    address_b = accept_setup["address_b"]
    room_id = utils.get_dm_room_id(address_a, address_b)

    mock_create.assert_awaited_once_with(mocker.ANY, room_id, address_a, address_b)


@pytest.mark.asyncio
async def test_accept_emits_room_ready_to_both_users(accept_setup):
    mock_emit = accept_setup["mock_emit"]
    room_id = utils.get_dm_room_id(accept_setup["address_a"], accept_setup["address_b"])
    personal_room_a = redis_utils.get_personal_room_key(accept_setup["address_a"])

    mock_emit.assert_any_await("room_ready", {"room_id": room_id}, room=personal_room_a)
    mock_emit.assert_any_await(
        "room_ready",
        {"room_id": room_id},
        room=redis_utils.get_personal_room_key(accept_setup["address_b"]),
    )


@pytest.mark.asyncio
async def test_accept_deletes_room_request(accept_setup, mocker):
    mock_delete = accept_setup["mock_delete_room_request"]
    mock_delete.assert_awaited_once_with(mocker.ANY, "req123")


def test_handle_join_room_exists():
    assert hasattr(manager.ws_manager, "handle_join_room")
    assert callable(manager.ws_manager.handle_join_room)


def test_join_room_handler_is_registered():
    handlers = manager.ws_manager.sio.handlers["/"]
    assert "join_room" in handlers
    assert callable(handlers["join_room"])


@pytest.mark.asyncio
async def test_join_room_handler_calls_handle(mocker):
    handler = manager.ws_manager.sio.handlers["/"]["join_room"]
    mock_handle = mocker.patch.object(manager.ws_manager, "handle_join_room")

    sid = "test_sid"
    data = {"room_id": "dm:0xaaa:0xbbb"}
    await handler(sid, data)

    mock_handle.assert_awaited_once_with(sid, data)


@pytest.mark.asyncio
async def test_handle_join_room_success_enters_and_confirms(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {"room_id": room_id}
    room_record = {"id": room_id, "user1": "0xaaa", "user2": "0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=room_record)
    mock_enter_room = mocker.patch.object(manager.ws_manager.sio, "enter_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_join_room(sid, data)

    assert result == {"status": "ok"}
    mock_get_room.assert_awaited_once()
    mock_enter_room.assert_awaited_once_with(sid, room_id)
    mock_emit.assert_awaited_once_with("joined_room", {"room_id": room_id}, room=sid)


@pytest.mark.asyncio
async def test_handle_join_room_room_not_found_does_nothing(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {"room_id": room_id}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=None)
    mock_enter_room = mocker.patch.object(manager.ws_manager.sio, "enter_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_join_room(sid, data)

    assert result == {"status": "invalid", "reason": "room_not_found"}
    mock_get_room.assert_awaited_once()
    mock_enter_room.assert_not_called()
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_join_room_user_not_participant_does_nothing(mocker):
    sid = "test_sid"
    address = "0xccc"
    room_id = "dm:0xaaa:0xbbb"
    data = {"room_id": room_id}
    room_record = {"id": room_id, "user1": "0xaaa", "user2": "0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=room_record)
    mock_enter_room = mocker.patch.object(manager.ws_manager.sio, "enter_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_join_room(sid, data)

    assert result == {"status": "invalid", "reason": "not_participant"}
    mock_get_room.assert_awaited_once()
    mock_enter_room.assert_not_called()
    mock_emit.assert_not_called()


def test_handle_send_message_exists():
    assert hasattr(manager.ws_manager, "handle_send_message")
    assert callable(manager.ws_manager.handle_send_message)


@pytest.mark.asyncio
async def test_handle_send_message_rejects_spoofed_sender(mocker):
    sid = "test_sid"
    session_address = "0xaaa"
    spoofed_address = "0xbbb"
    data = {
        "room_id": "dm:0xaaa:0xbbb",
        "sender_address": spoofed_address,
        "type": "text",
    }

    mocker.patch.object(
        manager.ws_manager.sio,
        "get_session",
        return_value={"address": session_address},
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "invalid", "reason": "spoofed_sender"}
    mock_emit.assert_not_called()
    mock_disconnect.assert_awaited_once_with(sid)


@pytest.mark.asyncio
async def test_handle_send_message_rejects_non_participant(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xbbb:0xccc"
    data = {
        "room_id": room_id,
        "sender_address": address,
        "type": "text",
    }
    room_record = {"id": room_id, "user1": "0xbbb", "user2": "0xccc"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=room_record)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "invalid", "reason": "not_participant"}
    mock_get_room.assert_awaited_once()
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "send_message", "reason": "not_allowed"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_send_message_rejects_room_not_found(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "room_id": room_id,
        "sender_address": address,
        "type": "text",
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=None)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "invalid", "reason": "room_not_found"}
    mock_get_room.assert_awaited_once()
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "send_message", "reason": "not_allowed"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_send_message_broadcasts_to_room(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "room_id": room_id,
        "sender_address": address,
        "type": "text",
        "content": "encrypted-content",
    }
    room_record = {"id": room_id, "user1": "0xaaa", "user2": "0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch("app.room.crud.get_room", return_value=room_record)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "ok"}
    mock_emit.assert_awaited_once_with("new_message", data, room=room_id)


def test_handle_key_exchange_request_exists():
    assert hasattr(manager.ws_manager, "handle_key_exchange_request")
    assert callable(manager.ws_manager.handle_key_exchange_request)


@pytest.mark.asyncio
async def test_handle_send_message_rejects_missing_room_id(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"sender_address": address}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "invalid", "reason": "missing_room_id"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "send_message", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_send_message_disconnects_without_session(mocker):
    sid = "test_sid"
    data = {"sender_address": "0xaaa", "room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(manager.ws_manager.sio, "get_session", return_value={})
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "invalid", "reason": "unauthorized"}
    mock_disconnect.assert_awaited_once_with(sid)
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_send_message_rejects_missing_sender_address(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "invalid", "reason": "missing_sender_address"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "send_message", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_send_message_returns_internal_error_on_db_failure(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {
        "room_id": "dm:0xaaa:0xbbb",
        "sender_address": address,
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch(
        "app.room.crud.get_room",
        side_effect=Exception("db down"),
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_send_message(sid, data)

    assert result == {"status": "error", "reason": "db_failure"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "send_message", "reason": "internal_error"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_join_room_disconnects_without_session(mocker):
    sid = "test_sid"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(manager.ws_manager.sio, "get_session", return_value={})
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_join_room(sid, data)

    assert result == {"status": "invalid", "reason": "unauthorized"}
    mock_disconnect.assert_awaited_once_with(sid)
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_join_room_rejects_missing_room_id(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_join_room(sid, data)

    assert result == {"status": "invalid", "reason": "missing_room_id"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "join_room", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_join_room_returns_internal_error_on_db_failure(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch(
        "app.room.crud.get_room",
        side_effect=Exception("db down"),
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_join_room(sid, data)

    assert result == {"status": "error", "reason": "db_failure"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "join_room", "reason": "internal_error"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_disconnects_without_session(mocker):
    sid = "test_sid"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(manager.ws_manager.sio, "get_session", return_value={})
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "unauthorized"}
    mock_disconnect.assert_awaited_once_with(sid)
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_missing_sender_address(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "missing_sender_address"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_request", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_spoofed_sender(mocker):
    sid = "test_sid"
    session_address = "0xaaa"
    spoofed_address = "0xbbb"
    data = {
        "sender_address": spoofed_address,
        "room_id": "dm:0xaaa:0xccc",
    }

    mocker.patch.object(
        manager.ws_manager.sio,
        "get_session",
        return_value={"address": session_address},
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "spoofed_sender"}
    mock_disconnect.assert_awaited_once_with(sid)
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_missing_room_id(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"sender_address": address}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "missing_room_id"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_request", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_missing_sender_package(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {
        "sender_address": address,
        "room_id": "dm:0xaaa:0xbbb",
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "missing_sender_package"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_request", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_room_not_found(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "sender_address": address,
        "room_id": room_id,
        "sender_package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=None)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "room_not_found"}
    mock_get_room.assert_awaited_once()
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_request", "reason": "not_allowed"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_rejects_non_participant(mocker):
    sid = "test_sid"
    address = "0xccc"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "sender_address": address,
        "room_id": room_id,
        "sender_package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch(
        "app.room.crud.get_room",
        return_value={"user1": "0xaaa", "user2": "0xbbb"},
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "invalid", "reason": "not_participant"}
    mock_get_room.assert_awaited_once()
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_request", "reason": "not_allowed"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_returns_internal_error_on_db_failure(
    mocker,
):
    sid = "test_sid"
    address = "0xaaa"
    data = {
        "sender_address": address,
        "room_id": "dm:0xaaa:0xbbb",
        "sender_package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch(
        "app.room.crud.get_room",
        side_effect=Exception("db down"),
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "error", "reason": "db_failure"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_request", "reason": "internal_error"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_request_broadcasts_to_room(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "type": "key_exchange_request",
        "request_id": "test-request-id",
        "sender_address": address,
        "room_id": room_id,
        "requested_master_key_id": "current",
        "sender_package": {"dummy": "package"},
    }
    room_record = {"id": room_id, "user1": "0xaaa", "user2": "0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch("app.room.crud.get_room", return_value=room_record)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_key_exchange_request(sid, data)

    assert result == {"status": "ok"}
    mock_emit.assert_awaited_once_with("key_exchange_request", data, room=room_id)


@pytest.mark.asyncio
async def test_handle_key_exchange_response_disconnects_without_session(mocker):
    sid = "test_sid"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(manager.ws_manager.sio, "get_session", return_value={})
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "unauthorized"}
    mock_disconnect.assert_awaited_once_with(sid)
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_missing_sender_address(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"room_id": "dm:0xaaa:0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "missing_sender_address"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_response", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_spoofed_sender(mocker):
    sid = "test_sid"
    session_address = "0xaaa"
    spoofed_address = "0xbbb"
    data = {
        "sender_address": spoofed_address,
        "room_id": "dm:0xaaa:0xccc",
        "package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio,
        "get_session",
        return_value={"address": session_address},
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "spoofed_sender"}
    mock_disconnect.assert_awaited_once_with(sid)
    mock_emit.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_missing_room_id(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"sender_address": address}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "missing_room_id"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_response", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_missing_package(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {
        "sender_address": address,
        "room_id": "dm:0xaaa:0xbbb",
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "missing_package"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_response", "reason": "invalid_request"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_room_not_found(mocker):
    sid = "test_sid"
    address = "0xaaa"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "sender_address": address,
        "room_id": room_id,
        "package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch("app.room.crud.get_room", return_value=None)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "room_not_found"}
    mock_get_room.assert_awaited_once()
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_response", "reason": "not_allowed"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_rejects_non_participant(mocker):
    sid = "test_sid"
    address = "0xccc"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "sender_address": address,
        "room_id": room_id,
        "package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mock_get_room = mocker.patch(
        "app.room.crud.get_room",
        return_value={"user1": "0xaaa", "user2": "0xbbb"},
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "invalid", "reason": "not_participant"}
    mock_get_room.assert_awaited_once()
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_response", "reason": "not_allowed"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_broadcasts_to_room(mocker):
    sid = "test_sid"
    address = "0xbbb"
    room_id = "dm:0xaaa:0xbbb"
    data = {
        "type": "key_exchange_response",
        "request_id": "test-request-id",
        "sender_address": address,
        "room_id": room_id,
        "package": {"dummy": "package"},
    }
    room_record = {"id": room_id, "user1": "0xaaa", "user2": "0xbbb"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch("app.room.crud.get_room", return_value=room_record)
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "ok"}
    mock_emit.assert_awaited_once_with("key_exchange_response", data, room=room_id)


@pytest.mark.asyncio
async def test_decline_returns_ok_status(decline_setup):
    assert decline_setup["result"] == {"status": "ok"}


@pytest.mark.asyncio
async def test_accept_returns_ok_status(accept_setup):
    assert accept_setup["result"] == {"status": "ok"}


@pytest.mark.asyncio
async def test_respond_to_room_request_rejects_unknown_action(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"request_id": "req123", "action": "unknown"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.room.redis_utils.get_room_request",
        return_value={"from": "0xaaa", "to": "0xbbb"},
    )
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_create_room = mocker.patch("app.room.crud.create_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    assert result == {"status": "invalid", "reason": "unknown_action"}
    mock_delete_room_request.assert_not_awaited()
    mock_create_room.assert_not_awaited()
    mock_emit.assert_not_awaited()


@pytest.mark.asyncio
async def test_respond_to_room_request_returns_early_if_no_address_in_session(mocker):
    sid = "test_sid"
    data = {"request_id": "req123", "action": "accept"}

    mocker.patch.object(manager.ws_manager.sio, "get_session", return_value={})
    mock_get_room_request = mocker.patch("app.room.redis_utils.get_room_request")
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_create_room = mocker.patch("app.room.crud.create_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    assert result == {"status": "invalid", "reason": "unauthorized"}
    mock_get_room_request.assert_not_awaited()
    mock_delete_room_request.assert_not_awaited()
    mock_create_room.assert_not_awaited()
    mock_emit.assert_not_awaited()


@pytest.mark.asyncio
async def test_respond_to_room_request_rejects_missing_request_id(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"action": "accept"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_get_room_request = mocker.patch("app.room.redis_utils.get_room_request")
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_create_room = mocker.patch("app.room.crud.create_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    assert result == {"status": "invalid", "reason": "missing_request_id"}
    mock_get_room_request.assert_not_awaited()
    mock_delete_room_request.assert_not_awaited()
    mock_create_room.assert_not_awaited()
    mock_emit.assert_not_awaited()


@pytest.mark.asyncio
async def test_respond_to_room_request_rejects_missing_action(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"request_id": "req123"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mock_get_room_request = mocker.patch("app.room.redis_utils.get_room_request")
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_create_room = mocker.patch("app.room.crud.create_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    assert result == {"status": "invalid", "reason": "missing_action"}
    mock_get_room_request.assert_not_awaited()
    mock_delete_room_request.assert_not_awaited()
    mock_create_room.assert_not_awaited()
    mock_emit.assert_not_awaited()


@pytest.mark.asyncio
async def test_respond_to_room_request_does_nothing_when_request_not_found(mocker):
    sid = "test_sid"
    address = "0xaaa"
    data = {"request_id": "req123", "action": "accept"}

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch("app.room.redis_utils.get_room_request", return_value=None)
    mock_delete_room_request = mocker.patch("app.room.redis_utils.delete_room_request")
    mock_create_room = mocker.patch("app.room.crud.create_room")
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")

    result = await manager.ws_manager.handle_respond_to_room_request(sid, data)

    assert result == {"status": "invalid", "reason": "request_not_found"}
    mock_delete_room_request.assert_not_awaited()
    mock_create_room.assert_not_awaited()
    mock_emit.assert_not_awaited()


@pytest.mark.asyncio
async def test_handle_key_exchange_response_returns_internal_error_on_db_failure(
    mocker,
):
    sid = "test_sid"
    address = "0xaaa"
    data = {
        "sender_address": address,
        "room_id": "dm:0xaaa:0xbbb",
        "package": {"dummy": "package"},
    }

    mocker.patch.object(
        manager.ws_manager.sio, "get_session", return_value={"address": address}
    )
    mocker.patch(
        "app.core.database.db_manager.get_conn",
        return_value=FakeAsyncContextManager(),
    )
    mocker.patch(
        "app.room.crud.get_room",
        side_effect=Exception("db down"),
    )
    mock_emit = mocker.patch.object(manager.ws_manager.sio, "emit")
    mock_disconnect = mocker.patch.object(manager.ws_manager.sio, "disconnect")

    result = await manager.ws_manager.handle_key_exchange_response(sid, data)

    assert result == {"status": "error", "reason": "db_failure"}
    mock_emit.assert_awaited_once_with(
        "error",
        {"event": "key_exchange_response", "reason": "internal_error"},
        room=sid,
    )
    mock_disconnect.assert_not_called()


def test_key_exchange_request_handler_is_registered():
    handlers = manager.ws_manager.sio.handlers["/"]
    assert "key_exchange_request" in handlers
    assert callable(handlers["key_exchange_request"])


@pytest.mark.asyncio
async def test_key_exchange_request_handler_calls_handle(mocker):
    handler = manager.ws_manager.sio.handlers["/"]["key_exchange_request"]
    mock_handle = mocker.patch.object(manager.ws_manager, "handle_key_exchange_request")

    sid = "test_sid"
    data = {"room_id": "dm:0xaaa:0xbbb"}
    await handler(sid, data)

    mock_handle.assert_awaited_once_with(sid, data)


def test_key_exchange_response_handler_is_registered():
    handlers = manager.ws_manager.sio.handlers["/"]
    assert "key_exchange_response" in handlers
    assert callable(handlers["key_exchange_response"])


@pytest.mark.asyncio
async def test_key_exchange_response_handler_calls_handle(mocker):
    handler = manager.ws_manager.sio.handlers["/"]["key_exchange_response"]
    mock_handle = mocker.patch.object(
        manager.ws_manager, "handle_key_exchange_response"
    )

    sid = "test_sid"
    data = {"room_id": "dm:0xaaa:0xbbb"}
    await handler(sid, data)

    mock_handle.assert_awaited_once_with(sid, data)
