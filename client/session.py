"""Client session: orchestrates connection and authentication."""

# path: client/session.py

# --- Imports ---

from enum import Enum

# --- Public API ---


class SessionState(Enum):
    DISCONNECTED = "disconnected"


class ClientSession:
    def __init__(self, storage, config):
        self.storage = storage
        self.config = config
        self.state = SessionState.DISCONNECTED
