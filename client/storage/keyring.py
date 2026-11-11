"""Keyring storage for device key."""

# path: client/storage/keyring.py

# --- Imports ---

import asyncio

import keyring

from client import utils

# --- Constants ---

SERVICE_NAME = "bytestream"
USERNAME = "device_key"

# --- Public API ---


def _validate_device_key(device_key: bytes) -> None:
    if not isinstance(device_key, bytes) or len(device_key) != 32:
        raise ValueError("device_key must be exactly 32 bytes")


async def save_device_key(device_key: bytes) -> None:
    _validate_device_key(device_key)
    encoded = utils.to_b64(device_key)
    await asyncio.to_thread(keyring.set_password, SERVICE_NAME, USERNAME, encoded)


async def load_device_key() -> bytes | None:
    raw = await asyncio.to_thread(keyring.get_password, SERVICE_NAME, USERNAME)
    if raw is None:
        return None
    return utils.from_b64(raw)
