"""Socket.IO manager: connection, rooms, and message handlers."""

# path: backend/app/ws/manager.py

# --- Imports ---

import asyncio
import secrets
import socketio
from app.core.database import db_manager
from app.core.redis import get_redis_pool
from app.core.config import get_settings
from app.core.logging import get_logger
from app.auth import challenge, security
from app.room import crud, utils, redis_utils

# --- Setup ---

logger = get_logger(__name__)
settings = get_settings()


# --- Public API ---


class SocketIOManager:
    def __init__(self):
        self.sio = socketio.AsyncServer(
            async_mode="asgi",
            cors_allowed_origins="*",
            logger=logger,
            engineio_logger=False,
        )
        self._register_handlers()

    def _register_handlers(self):
        @self.sio.event
        async def connect(sid, environ):
            return await self.handle_connect(sid, environ)

        @self.sio.event
        async def disconnect(sid):
            await self._handle_disconnect(sid)

        @self.sio.event
        async def init_session(sid):
            await self.handle_init_session(sid)

        @self.sio.event
        async def create_room_request(sid, data):
            await self.handle_create_room_request(sid, data)

        @self.sio.event
        async def respond_to_room_request(sid, data):
            await self.handle_respond_to_room_request(sid, data)

        @self.sio.event
        async def join_room(sid, data):
            await self.handle_join_room(sid, data)

        @self.sio.event
        async def auth_response(sid, data):
            await self.handle_auth_response(sid, data)

        @self.sio.event
        async def send_message(sid, data):
            await self.handle_send_message(sid, data)

        @self.sio.event
        async def key_exchange_request(sid, data):
            await self.handle_key_exchange_request(sid, data)

        @self.sio.event
        async def key_exchange_response(sid, data):
            await self.handle_key_exchange_response(sid, data)

    async def handle_connect(self, sid, environ):
        redis = get_redis_pool()
        challenge_value = challenge.generate_challenge()
        await challenge.store_challenge(redis, sid, challenge_value)
        await self.sio.emit("auth_challenge", {"challenge": challenge_value}, room=sid)
        asyncio.create_task(
            self._disconnect_if_not_authenticated(sid, settings.challenge_ttl_seconds)
        )
        logger.info(f"Sent auth_challenge to sid {sid}")
        return True

    async def handle_auth_response(self, sid, data):
        redis = get_redis_pool()
        challenge_value = await challenge.get_challenge(redis, sid)
        if challenge_value is None:
            logger.warning(f"No challenge for sid {sid}, disconnecting")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "no_challenge"}

        address = data.get("address")
        if not address:
            logger.warning(f"Missing address in auth_response from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "missing_address"}

        signature_b64 = data.get("signature")
        if not signature_b64:
            logger.warning(f"Missing signature in auth_response from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "missing_signature"}

        package = data.get("package")
        if not package:
            logger.warning(f"Missing package in auth_response from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "missing_package"}

        if not security.verify_key_package(package):
            logger.warning(f"Invalid package signature from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "invalid_package"}

        if package.get("eth_address") != address:
            logger.warning(f"Address mismatch in auth_response from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "address_mismatch"}

        if address != address.lower():
            logger.warning(f"Address is not lowercase in auth_response from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "address_not_lowercase"}

        if not security.verify_ed25519_signature(
            package["ed25519_public_key"],
            challenge_value.encode(),
            signature_b64,
        ):
            logger.warning(f"Invalid ed25519 signature from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "invalid_ed25519_signature"}

        await challenge.delete_challenge(redis, sid)
        await self.sio.save_session(sid, {"address": address})
        await self.sio.emit("auth_ok", room=sid)
        logger.info(f"Client {address} authenticated with sid {sid}")
        return {"status": "ok"}

    async def handle_send_message(self, sid, data):
        session = await self.sio.get_session(sid)
        address = session.get("address") if session else None
        if not address:
            logger.warning(f"Unauthenticated send_message from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "unauthorized"}

        sender_address = data.get("sender_address")
        if not sender_address:
            logger.warning(f"Missing sender_address in send_message from sid {sid}")
            await self._emit_error(sid, "send_message", "invalid_request")
            return {"status": "invalid", "reason": "missing_sender_address"}
        if sender_address != address:
            logger.warning(f"Spoofed sender_address from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "spoofed_sender"}

        room_id = data.get("room_id")
        if not room_id:
            logger.warning(f"Missing room_id in send_message from sid {sid}")
            await self._emit_error(sid, "send_message", "invalid_request")
            return {"status": "invalid", "reason": "missing_room_id"}

        try:
            async with db_manager.get_conn() as conn:
                room = await crud.get_room(conn, room_id)
        except Exception as e:
            logger.exception(f"DB error in send_message from sid {sid}: {e}")
            await self._emit_error(sid, "send_message", "internal_error")
            return {"status": "error", "reason": "db_failure"}

        if not room:
            logger.info(f"Room not found: {room_id}")
            await self._emit_error(sid, "send_message", "not_allowed")
            return {"status": "invalid", "reason": "room_not_found"}
        if address not in (room["user1"], room["user2"]):
            logger.info(f"Non-participant send attempt: {address} / {room_id}")
            await self._emit_error(sid, "send_message", "not_allowed")
            return {"status": "invalid", "reason": "not_participant"}

        await self.sio.emit("new_message", data, room=room_id)
        return {"status": "ok"}

    async def handle_key_exchange_request(self, sid, data):
        session = await self.sio.get_session(sid)
        address = session.get("address") if session else None
        if not address:
            logger.warning(f"Unauthenticated key_exchange_request from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "unauthorized"}

        sender_address = data.get("sender_address")
        if not sender_address:
            logger.warning(
                f"Missing sender_address in key_exchange_request from sid {sid}"
            )
            await self._emit_error(sid, "key_exchange_request", "invalid_request")
            return {"status": "invalid", "reason": "missing_sender_address"}
        if sender_address != address:
            logger.warning(f"Spoofed sender_address from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "spoofed_sender"}

        room_id = data.get("room_id")
        if not room_id:
            logger.warning(f"Missing room_id in key_exchange_request from sid {sid}")
            await self._emit_error(sid, "key_exchange_request", "invalid_request")
            return {"status": "invalid", "reason": "missing_room_id"}

        sender_package = data.get("sender_package")
        if not sender_package:
            logger.warning(
                f"Missing sender_package in key_exchange_request from sid {sid}"
            )
            await self._emit_error(sid, "key_exchange_request", "invalid_request")
            return {"status": "invalid", "reason": "missing_sender_package"}

        try:
            async with db_manager.get_conn() as conn:
                room = await crud.get_room(conn, room_id)
        except Exception as e:
            logger.exception(f"DB error in key_exchange_request from sid {sid}: {e}")
            await self._emit_error(sid, "key_exchange_request", "internal_error")
            return {"status": "error", "reason": "db_failure"}

        if not room:
            logger.info(f"Key exchange denied for {address} / {room_id}")
            await self._emit_error(sid, "key_exchange_request", "not_allowed")
            return {"status": "invalid", "reason": "room_not_found"}
        if address not in (room["user1"], room["user2"]):
            logger.info(f"Key exchange denied for {address} / {room_id}")
            await self._emit_error(sid, "key_exchange_request", "not_allowed")
            return {"status": "invalid", "reason": "not_participant"}

        await self.sio.emit("key_exchange_request", data, room=room_id)
        return {"status": "ok"}

    async def handle_key_exchange_response(self, sid, data):
        session = await self.sio.get_session(sid)
        address = session.get("address") if session else None
        if not address:
            logger.warning(f"Unauthenticated key_exchange_response from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "unauthorized"}

        sender_address = data.get("sender_address")
        if not sender_address:
            logger.warning(
                f"Missing sender_address in key_exchange_response from sid {sid}"
            )
            await self._emit_error(sid, "key_exchange_response", "invalid_request")
            return {"status": "invalid", "reason": "missing_sender_address"}
        if sender_address != address:
            logger.warning(f"Spoofed sender_address from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "spoofed_sender"}

        room_id = data.get("room_id")
        if not room_id:
            logger.warning(f"Missing room_id in key_exchange_response from sid {sid}")
            await self._emit_error(sid, "key_exchange_response", "invalid_request")
            return {"status": "invalid", "reason": "missing_room_id"}

        package = data.get("package")
        if not package:
            logger.warning(f"Missing package in key_exchange_response from sid {sid}")
            await self._emit_error(sid, "key_exchange_response", "invalid_request")
            return {"status": "invalid", "reason": "missing_package"}

        try:
            async with db_manager.get_conn() as conn:
                room = await crud.get_room(conn, room_id)
        except Exception as e:
            logger.exception(f"DB error in key_exchange_response from sid {sid}: {e}")
            await self._emit_error(sid, "key_exchange_response", "internal_error")
            return {"status": "error", "reason": "db_failure"}

        if not room:
            logger.info(f"Key exchange denied for {address} / {room_id}")
            await self._emit_error(sid, "key_exchange_response", "not_allowed")
            return {"status": "invalid", "reason": "room_not_found"}
        if address not in (room["user1"], room["user2"]):
            logger.info(f"Key exchange denied for {address} / {room_id}")
            await self._emit_error(sid, "key_exchange_response", "not_allowed")
            return {"status": "invalid", "reason": "not_participant"}

        await self.sio.emit("key_exchange_response", data, room=room_id)
        return {"status": "ok"}

    async def _disconnect_if_not_authenticated(self, sid, timeout: int) -> None:
        await asyncio.sleep(timeout)
        session = await self.sio.get_session(sid)
        if not session or "address" not in session:
            logger.warning(f"Disconnecting unauthenticated sid {sid}")
            await self.sio.disconnect(sid)

    async def _handle_disconnect(self, sid):
        session = await self.sio.get_session(sid)
        address = session.get("address") if session else None
        logger.info(f"Client {address} disconnected (sid {sid})")

    async def _emit_error(self, sid, event: str, reason: str) -> None:
        await self.sio.emit("error", {"event": event, "reason": reason}, room=sid)

    async def handle_init_session(self, sid: str):
        """Handle client initialization: join personal room and send confirmation."""
        session = await self.sio.get_session(sid)
        address = session.get("address")
        if not address:
            logger.error(f"No address in session for sid {sid}, cannot init session")
            return {"status": "invalid", "reason": "unauthorized"}
        personal_room = redis_utils.get_personal_room_key(address)
        await self.sio.enter_room(sid, personal_room)
        logger.info(f"Client {address} joined personal room {personal_room}")
        await self.sio.emit("session_initialized", room=sid)
        return {"status": "ok"}

    def get_asgi_app(self, fastapi_app):
        return socketio.ASGIApp(self.sio, other_asgi_app=fastapi_app)

    async def handle_create_room_request(self, sid, data):
        session = await self.sio.get_session(sid)
        address = session.get("address")
        if not address:
            return {"status": "invalid", "reason": "unauthorized"}

        target = data.get("target_address")
        if not target:
            return {"status": "invalid", "reason": "missing_target_address"}

        if not utils.is_valid_eth_address(target):
            return {"status": "invalid", "reason": "invalid_target_address"}

        target = utils.normalize_address(target)

        async with db_manager.get_conn() as conn:
            if await crud.room_exists(conn, address, target):
                room_id = utils.get_dm_room_id(address, target)
                await self.sio.enter_room(sid, room_id)
                await self.sio.emit("room_ready", {"room_id": room_id}, room=sid)
                return {"status": "ok"}

        request_id = secrets.token_urlsafe(16)
        redis = get_redis_pool()
        await redis_utils.save_room_request(redis, request_id, address, target)

        personal_room = redis_utils.get_personal_room_key(target)
        await self.sio.emit(
            "room_invitation",
            {"from": address, "request_id": request_id},
            room=personal_room,
        )
        return {"status": "ok"}

    async def handle_respond_to_room_request(self, sid, data):
        session = await self.sio.get_session(sid)
        address = session.get("address")
        if not address:
            return {"status": "invalid", "reason": "unauthorized"}

        request_id = data.get("request_id")
        if not request_id:
            return {"status": "invalid", "reason": "missing_request_id"}

        action = data.get("action")
        if not action:
            return {"status": "invalid", "reason": "missing_action"}

        redis = get_redis_pool()
        request_info = await redis_utils.get_room_request(redis, request_id)
        if not request_info:
            return {"status": "invalid", "reason": "request_not_found"}

        from_address = request_info["from"]

        if action == "decline":
            await redis_utils.delete_room_request(redis, request_id)
            personal_room = redis_utils.get_personal_room_key(from_address)
            await self.sio.emit("room_declined", room=personal_room)
            return {"status": "ok"}

        if action == "accept":
            to_address = request_info["to"]
            room_id = utils.get_dm_room_id(from_address, to_address)

            async with db_manager.get_conn() as conn:
                await crud.create_room(conn, room_id, from_address, to_address)

            await redis_utils.delete_room_request(redis, request_id)

            await self.sio.emit(
                "room_ready",
                {"room_id": room_id},
                room=redis_utils.get_personal_room_key(from_address),
            )
            await self.sio.emit(
                "room_ready",
                {"room_id": room_id},
                room=redis_utils.get_personal_room_key(address),
            )
            return {"status": "ok"}

        return {"status": "invalid", "reason": "unknown_action"}

    async def handle_join_room(self, sid, data):
        session = await self.sio.get_session(sid)
        address = session.get("address") if session else None
        if not address:
            logger.warning(f"Unauthenticated join_room from sid {sid}")
            await self.sio.disconnect(sid)
            return {"status": "invalid", "reason": "unauthorized"}

        room_id = data.get("room_id")
        if not room_id:
            logger.warning(f"Missing room_id in join_room from sid {sid}")
            await self._emit_error(sid, "join_room", "invalid_request")
            return {"status": "invalid", "reason": "missing_room_id"}

        try:
            async with db_manager.get_conn() as conn:
                room = await crud.get_room(conn, room_id)
        except Exception as e:
            logger.exception(f"DB error in join_room from sid {sid}: {e}")
            await self._emit_error(sid, "join_room", "internal_error")
            return {"status": "error", "reason": "db_failure"}

        if not room:
            return {"status": "invalid", "reason": "room_not_found"}

        if address not in (room["user1"], room["user2"]):
            return {"status": "invalid", "reason": "not_participant"}

        await self.sio.enter_room(sid, room_id)
        await self.sio.emit("joined_room", {"room_id": room_id}, room=sid)
        return {"status": "ok"}


ws_manager = SocketIOManager()
