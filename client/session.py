"""Client session: orchestrates connection and authentication."""

# path: client/session.py

# --- Imports ---

import asyncio
import base64
import logging
from enum import Enum

import client.crypto as crypto
from client.keystore.browser import packages as browser_packages
from client.keystore.memory import session
from client.keystore.tab import tab_state
from client.network import client as network_client

logger = logging.getLogger(__name__)

# --- Public API ---


class SessionState(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    AUTHENTICATING = "authenticating"
    AUTHENTICATED = "authenticated"
    ERROR = "error"


class ClientSession:
    def __init__(self, storage, config):
        self.storage = storage
        self.config = config
        self.state = SessionState.DISCONNECTED
        self.authenticated_event = asyncio.Event()
        self._network = None
        self._connect_task = None
        self._connect_error = None

    async def __aenter__(self) -> "ClientSession":
        self._network = network_client.NetworkClient(
            self.config,
            handlers={
                "auth_challenge": self._on_auth_challenge,
                "auth_ok": self._on_auth_ok,
            },
        )
        self.state = SessionState.CONNECTING
        logger.info("Connecting to %s", self.config.url)
        self._connect_task = asyncio.create_task(self._connect_and_auth())
        return self

    async def _connect_and_auth(self) -> None:
        try:
            await self._network.__aenter__()
            self.state = SessionState.CONNECTED
            logger.info("Connected to server")
        except Exception as e:
            self.state = SessionState.ERROR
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

    async def __aexit__(self, *exc) -> None:
        if self._connect_task is not None and not self._connect_task.done():
            self._connect_task.cancel()
            try:
                await self._connect_task
            except asyncio.CancelledError:
                pass
        if self._network is not None:
            await self._network.__aexit__(*exc)
            self._network = None
        self.state = SessionState.DISCONNECTED

    async def _on_auth_challenge(self, data: dict) -> None:
        await self._network.wait_connected()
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
        await self._network.emit(
            "auth_response",
            {
                "address": address,
                "signature": signature_b64,
                "package": package,
            },
        )

    async def _on_auth_ok(self) -> None:
        self.state = SessionState.AUTHENTICATED
        self.authenticated_event.set()

    async def wait_authenticated(self, timeout: float = 5.0) -> None:
        await asyncio.wait_for(self.authenticated_event.wait(), timeout=timeout)
