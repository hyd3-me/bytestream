"""Server configuration model."""

# path: client/network/config.py

# --- Imports ---

from pydantic import BaseModel, AnyHttpUrl

from client.network import types

# --- Public API ---


class ServerConfig(BaseModel):
    url: AnyHttpUrl = types.DEFAULT_SERVER_URL
    connection_type: types.ConnectionType = types.ConnectionType.INTERNET


def normalize_server_url(url: str) -> str:
    pass
