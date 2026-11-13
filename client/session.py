"""Client session: orchestrates connection and authentication."""

# path: client/session.py

# --- Imports ---

from enum import Enum

from client.network import client as network_client

# --- Public API ---


class SessionState(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    AUTHENTICATING = "authenticating"
    AUTHENTICATED = "authenticated"
    ERROR = "error"


class ClientSession:
    def __init__(self, storage, config):
        self.storage = storage
        self.config = config
        self.state = SessionState.DISCONNECTED
        self._network = None

    async def __aenter__(self) -> "ClientSession":
        self._network = network_client.NetworkClient(self.config)
        await self._network.__aenter__()
        self.state = SessionState.CONNECTING
        return self

    async def __aexit__(self, *exc) -> None:
        if self._network is not None:
            await self._network.__aexit__(*exc)
            self._network = None
        self.state = SessionState.DISCONNECTED
