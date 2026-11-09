"""Device key verification using KCV (Key Check Value)."""

# path: client/storage/device.py

# --- Imports ---

from client.storage.base import Storage

# --- Public API ---


def save_kcv(storage: Storage, device_key: bytes) -> None:
    pass


def verify_kcv(storage: Storage, device_key: bytes) -> bool:
    pass
