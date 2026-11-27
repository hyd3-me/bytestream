"""Server configuration model."""

# path: client/network/config.py

# --- Imports ---

from urllib.parse import urlparse

from pydantic import BaseModel, AnyHttpUrl

from client.network import types

# --- Public API ---


class ServerConfig(BaseModel):
    url: AnyHttpUrl = types.DEFAULT_SERVER_URL
    connection_type: types.ConnectionType = types.ConnectionType.INTERNET


class ClientConfig(BaseModel):
    server: ServerConfig = ServerConfig()
    db_path: str = ":memory:"


def normalize_server_url(url: str) -> str:
    if url:
        parsed = urlparse(url)
        if not parsed.scheme:
            url = f"https://{url}"
    return url
