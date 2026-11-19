"""Network connection types."""

# path: client/network/types.py

# --- Imports ---

from enum import Enum

# --- Public API ---


DEFAULT_SERVER_URL = "https://bytestream.app"


class ConnectionType(Enum):
    INTERNET = "internet"
    # MESH = "mesh"  # Not implemented yet


class ConnectionState(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
