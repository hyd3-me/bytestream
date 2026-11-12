"""Network client for interacting with the server."""

# path: client/network/client.py

# --- Imports ---

import socketio

from client.network import types

# --- Public API ---


class NetworkClient:
    def __init__(
        self, connection_type: types.ConnectionType = types.ConnectionType.INTERNET
    ):
        self.connection_type = connection_type
        self._sio = None

    async def __aenter__(self) -> "NetworkClient":
        self._sio = socketio.AsyncClient()
        await self._sio.connect("http://127.0.0.1:8000")
        return self

    async def __aexit__(self, *exc) -> None:
        if self._sio is not None:
            await self._sio.disconnect()
            self._sio = None
