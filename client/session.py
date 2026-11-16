"""Client session: orchestrates connection and authentication."""

# path: client/session.py

# --- Imports ---

import asyncio
import base64
from enum import Enum

import client.crypto as crypto
from client.keystore.browser import packages as browser_packages
from client.keystore.memory import session
from client.keystore.tab import tab_state
from client.network import client as network_client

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

    async def __aenter__(self) -> "ClientSession":
        self._network = network_client.NetworkClient(
            self.config,
            handlers={
                "auth_challenge": self._on_auth_challenge,
                "auth_ok": self._on_auth_ok,
            },
        )
        self.state = SessionState.CONNECTING
        try:
            await self._network.__aenter__()
            self.state = SessionState.CONNECTED
        except Exception:
            self.state = SessionState.ERROR
            raise
        return self

    async def __aexit__(self, *exc) -> None:
        if self._network is not None:
            await self._network.__aexit__(*exc)
            self._network = None
        self.state = SessionState.DISCONNECTED

    async def _on_auth_challenge(self, data: dict) -> None:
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
