"""Network client for interacting with the server."""

# path: client/network/client.py

# --- Imports ---

import socketio

from client.network import config as network_config

# --- Public API ---


class NetworkClient:
    def __init__(
        self,
        config: network_config.ServerConfig | None = None,
        handlers: dict | None = None,
    ):
        self.config = config or network_config.ServerConfig()
        self.handlers = handlers or {}
        self._sio = None

    async def __aenter__(self) -> "NetworkClient":
        self._sio = socketio.AsyncClient()
        for event, handler in self.handlers.items():
            self._sio.on(event, handler)
        await self._sio.connect(str(self.config.url))
        return self

    async def __aexit__(self, *exc) -> None:
        if self._sio is not None:
            await self._sio.disconnect()
            self._sio = None

    async def emit(self, event: str, data: dict) -> None:
        if self._sio is not None:
            await self._sio.emit(event, data)
