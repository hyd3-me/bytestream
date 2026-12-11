"""Server configuration model."""

# path: client/network/config.py

# --- Imports ---

import os
from pathlib import Path
from urllib.parse import urlparse

from pydantic import BaseModel, AnyHttpUrl

from client.network import types

# --- Setup ---

APP_NAME = "bytestream"
DB_FILENAME = "client.db"


def _data_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / APP_NAME


# --- Public API ---


class ServerConfig(BaseModel):
    url: AnyHttpUrl = types.DEFAULT_SERVER_URL
    connection_type: types.ConnectionType = types.ConnectionType.INTERNET


class ClientConfig(BaseModel):
    server: ServerConfig = ServerConfig()
    debug: bool = False

    @property
    def db_path(self) -> str:
        if self.debug:
            return ":memory:"
        return str(_data_dir() / DB_FILENAME)


def normalize_server_url(url: str) -> str:
    if url:
        parsed = urlparse(url)
        if not parsed.scheme:
            url = f"https://{url}"
    return url
