"""Client session: orchestrates connection and authentication."""

# path: client/session.py

# --- Imports ---

import asyncio
import base64
import logging
from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from enum import Enum

import aioconsole

import client.crypto as crypto
import client.state as state
from client.keystore.browser import packages as browser_packages
from client.keystore.memory import session
from client.keystore.tab import tab_state
from client.network import client as network_client
from client.network import config as network_config
from client.storage.sqlite import SQLiteStorage

logger = logging.getLogger(__name__)

# --- Public API ---


class SessionState(Enum):
    NOT_AUTHENTICATED = "not_authenticated"
    AUTHENTICATING = "authenticating"
    AUTHENTICATED = "authenticated"
    ERROR = "error"


class ClientSession(state.StateObservable):
    def __init__(self, storage, default_transport):
        self.storage = storage
        self._transports = {"default": default_transport}
        self._init_observable(SessionState.NOT_AUTHENTICATED)
        self.authenticated_event = asyncio.Event()
        self._connect_task = None
        self._connect_error = None

    @property
    def default_transport(self):
        return self._transports["default"]

    def add_transport(self, name: str, transport) -> None:
        self._transports[name] = transport

    async def __aenter__(self) -> "ClientSession":
        self.default_transport.on("auth_challenge", self._on_auth_challenge)
        self.default_transport.on("auth_ok", self._on_auth_ok)
        logger.info("Registered auth handlers on default transport")
        return self

    async def _connect_and_auth(self) -> None:
        try:
            await self.default_transport.connect()
            logger.info("Connected to server")
        except Exception as e:
            self._connect_error = e
            logger.error("Connection failed: %s", e)

    async def wait_connected(self) -> None:
        if self._connect_task is None:
            raise RuntimeError("ClientSession not started")
        try:
            await self._connect_task
        except asyncio.CancelledError:
            raise RuntimeError("Connection was cancelled")
        if self._connect_error is not None:
            raise self._connect_error

    def start_connecting(self) -> None:
        self._connect_task = asyncio.create_task(self._connect_and_auth())

    async def run(self) -> None:
        self.start_connecting()
        try:
            await self._run_repl()
        finally:
            if not self._connect_task.done():
                self._connect_task.cancel()
                try:
                    await self._connect_task
                except asyncio.CancelledError:
                    pass

    async def _run_repl(self) -> None:
        while True:
            line = await aioconsole.ainput("> ")
            if line.strip() == "/quit":
                break

    async def __aexit__(self, *exc) -> None:
        if self._connect_task is not None and not self._connect_task.done():
            self._connect_task.cancel()
            try:
                await self._connect_task
            except asyncio.CancelledError:
                pass
        self._set_state(SessionState.NOT_AUTHENTICATED)

    async def _on_auth_challenge(self, data: dict) -> None:
        self._set_state(SessionState.AUTHENTICATING)
        await self.default_transport.wait_connected()
        address = tab_state.get_active_address()
        own_mkid = await tab_state.get_current_master_key_id(self.storage, address)
        own_keys = session.get_session_keys(address, own_mkid)
        signature = crypto.sign_payload(
            own_keys["ed25519_private"], data["challenge"].encode()
        )
        signature_b64 = base64.b64encode(signature).decode("ascii")
        package = await browser_packages.get_key_package_by_id(
            self.storage, address, own_mkid
        )
        await self.default_transport.emit(
            "auth_response",
            {
                "address": address,
                "signature": signature_b64,
                "package": package,
            },
        )

    async def _on_auth_ok(self) -> None:
        self._set_state(SessionState.AUTHENTICATED)
        self.authenticated_event.set()

    async def wait_authenticated(self, timeout: float = 5.0) -> None:
        await asyncio.wait_for(self.authenticated_event.wait(), timeout=timeout)


@asynccontextmanager
async def open_session(
    config: network_config.ClientConfig,
) -> AsyncIterator[ClientSession]:
    """Assemble storage, transport and session, managing their lifetimes."""
    async with AsyncExitStack() as stack:
        storage = await stack.enter_async_context(SQLiteStorage(config.db_path))
        transport = await stack.enter_async_context(
            network_client.NetworkClient(config.server)
        )
        client_session = await stack.enter_async_context(
            ClientSession(storage, transport)
        )
        yield client_session
