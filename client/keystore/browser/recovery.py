"""Recovery blobs: encrypted master keys retrievable after closing the tab."""

# path: client/keystore/browser/recovery.py

# --- Imports ---

from client.keystore import serialization
from client.storage.base import Storage

# --- Constants ---

_KEY_PREFIX = "keystore:recovery:"

# --- Public API ---


async def store_master_key_for_recovery(
    storage: Storage, master_key_id: str, ciphertext: bytes, nonce: bytes
) -> None:
    blob = serialization.pack_encrypted_blob(ciphertext, nonce)
    await storage.set(f"{_KEY_PREFIX}{master_key_id}", blob)


async def load_master_key_for_recovery(
    storage: Storage, master_key_id: str
) -> tuple[bytes, bytes] | None:
    blob = await storage.get(f"{_KEY_PREFIX}{master_key_id}")
    if blob is None:
        return None
    return serialization.unpack_encrypted_blob(blob)


async def delete_master_key(storage: Storage, master_key_id: str) -> None:
    await storage.delete(f"{_KEY_PREFIX}{master_key_id}")
