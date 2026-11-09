"""Keyring storage for device key."""

# path: client/storage/keyring.py

# --- Imports ---

import base64

import keyring

# --- Constants ---

SERVICE_NAME = "bytestream"
USERNAME = "device_key"

# --- Public API ---


def save_device_key(device_key: bytes) -> None:
    encoded = base64.b64encode(device_key).decode("ascii")
    keyring.set_password(SERVICE_NAME, USERNAME, encoded)


def load_device_key() -> bytes | None:
    encoded = keyring.get_password(SERVICE_NAME, USERNAME)
    if encoded is None:
        return None
    return base64.b64decode(encoded)
