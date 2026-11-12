"""Network client for interacting with the server."""

# path: client/network/client.py

# --- Imports ---

from client.network import types

# --- Public API ---


class NetworkClient:
    def __init__(
        self, connection_type: types.ConnectionType = types.ConnectionType.INTERNET
    ):
        self.connection_type = connection_type
        self._sio = None
