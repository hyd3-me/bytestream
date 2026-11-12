"""Network connection types."""

# path: client/network/types.py

# --- Imports ---

from enum import Enum

# --- Public API ---


class ConnectionType(Enum):
    INTERNET = "internet"
    # MESH = "mesh"  # Not implemented yet
