"""Network client for interacting with the server."""

# path: client/network/client.py

# --- Imports ---

import asyncio

import socketio

from client.network import config as network_config
from client.network import types as network_types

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
        self.connected_event = asyncio.Event()
        self.state = network_types.ConnectionState.DISCONNECTED

    async def __aenter__(self) -> "NetworkClient":
        self._sio = socketio.AsyncClient()

        @self._sio.on("connect")
        async def _on_connect():
            self.connected_event.set()

        for event, handler in self.handlers.items():
            self._sio.on(event, handler)

        await self._sio.connect(str(self.config.url), transports=["websocket"])
        await self.connected_event.wait()
        return self

    async def __aexit__(self, *exc) -> None:
        if self._sio is not None:
            await self._sio.disconnect()
            self._sio = None

    async def wait_connected(self) -> None:
        await self.connected_event.wait()

    async def emit(self, event: str, data: dict) -> None:
        if self._sio is not None:
            await self._sio.emit(event, data)
