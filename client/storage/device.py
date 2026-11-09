"""Device key verification using KCV (Key Check Value)."""

# path: client/storage/device.py

# --- Imports ---

import hashlib
import hmac

from client.storage.base import Storage

# --- Constants ---

KCV_KEY = "system:device_key_verifier"

# --- Public API ---


async def save_kcv(storage: Storage, device_key: bytes) -> None:
    kcv = hashlib.sha256(device_key).digest()
    await storage.set(KCV_KEY, kcv)


async def verify_kcv(storage: Storage, device_key: bytes) -> bool:
    stored = await storage.get(KCV_KEY)
    if stored is None:
        return False
    expected = hashlib.sha256(device_key).digest()
    return hmac.compare_digest(stored, expected)
