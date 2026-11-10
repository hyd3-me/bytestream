"""Tab-scoped keys: tab secret for F5 recovery."""

# path: client/keystore/tab/tab_keys.py

# --- Imports ---

from client.keystore import serialization
from client.storage.base import Storage

# --- Constants ---

_KEY_PREFIX = "keystore:tab:"

# --- Storage ---

_tab_secret = None

# --- Public API ---


def set_tab_secret(secret: bytes) -> None:
    global _tab_secret
    _tab_secret = secret


def get_tab_secret() -> bytes | None:
    return _tab_secret


async def store_master_key_for_tab(
    storage: Storage, master_key_id: str, ciphertext: bytes, nonce: bytes
) -> None:
    blob = serialization.pack_encrypted_blob(ciphertext, nonce)
    await storage.set(f"{_KEY_PREFIX}{master_key_id}", blob)


async def load_master_key_for_tab(
    storage: Storage, master_key_id: str
) -> tuple[bytes, bytes] | None:
    blob = await storage.get(f"{_KEY_PREFIX}{master_key_id}")
    if blob is None:
        return None
    return serialization.unpack_encrypted_blob(blob)
