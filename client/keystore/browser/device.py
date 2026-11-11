"""Browser-wide device key: generated once, stored in keyring."""

# path: client/keystore/browser/device.py

# --- Imports ---

import secrets

from client.storage import keyring

# --- Public API ---


async def get_or_create_device_key() -> bytes:
    device_key = await keyring.load_device_key()
    if device_key is None:
        device_key = secrets.token_bytes(32)
        await keyring.save_device_key(device_key)
    return device_key
