"""Network client for interacting with the server."""

# path: client/network/client.py

# --- Imports ---

import asyncio

import socketio

from client.network import config as network_config
from client.network import types as network_types
import client.state as state

# --- Public API ---


class NetworkClient(state.StateObservable):
    def __init__(
        self,
        config: network_config.ServerConfig | None = None,
        handlers: dict | None = None,
    ):
        self.config = config or network_config.ServerConfig()
        self.handlers = handlers or {}
        self._sio = None
        self.connected_event = asyncio.Event()
        self._init_observable(network_types.ConnectionState.DISCONNECTED)

    async def __aenter__(self) -> "NetworkClient":
        self._sio = socketio.AsyncClient()
        self._sio.on("connect", self._on_connect)
        self._sio.on("disconnect", self._on_disconnected)
        for event, handler in self.handlers.items():
            self._sio.on(event, handler)
        return self

    async def _on_connect(self) -> None:
        self._set_state(network_types.ConnectionState.CONNECTED)
        self.connected_event.set()

    async def _on_disconnected(self) -> None:
        self._set_state(network_types.ConnectionState.DISCONNECTED)
        self.connected_event.clear()

    def on(self, event: str, handler) -> None:
        if self._sio is None:
            raise RuntimeError("NetworkClient is not entered (use async with)")
        self._sio.on(event, handler)

    async def connect(self) -> None:
        """Initiate connection to the server."""
        self._set_state(network_types.ConnectionState.CONNECTING)
        try:
            await self._sio.connect(str(self.config.url), transports=["websocket"])
        except Exception:
            self._set_state(network_types.ConnectionState.ERROR)
            raise

    async def __aexit__(self, *exc) -> None:
        if self._sio is not None:
            await self._sio.disconnect()
            self._sio = None

    async def wait_connected(self) -> None:
        await self.connected_event.wait()

    async def emit(self, event: str, data: dict) -> None:
        if self._sio is not None:
            await self._sio.emit(event, data)
