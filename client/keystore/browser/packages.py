"""Public key package storage: own and peer packages."""

# path: client/keystore/browser/packages.py

# --- Imports ---

import json

from client.storage.base import Storage

# --- Constants ---

_PKG_PREFIX = "keystore:package:"
_LATEST_PREFIX = "keystore:latest_peer:"

# --- Public API ---


async def store_key_package(storage: Storage, package: dict) -> None:
    eth_address = package["eth_address"]
    master_key_id = package["master_key_id"]
    raw = json.dumps(package).encode("utf-8")
    await storage.set(f"{_PKG_PREFIX}{eth_address}:{master_key_id}", raw)
    await storage.set(f"{_LATEST_PREFIX}{eth_address}", master_key_id.encode("utf-8"))


async def get_key_package_by_id(
    storage: Storage, eth_address: str, master_key_id: str
) -> dict | None:
    raw = await storage.get(f"{_PKG_PREFIX}{eth_address}:{master_key_id}")
    if raw is None:
        return None
    return json.loads(raw.decode("utf-8"))


async def clear_packages(storage: Storage, eth_address: str) -> None:
    keys = await storage.keys(f"{_PKG_PREFIX}{eth_address}:")
    for key in keys:
        await storage.delete(key)
    await storage.delete(f"{_LATEST_PREFIX}{eth_address}")


async def get_peer_key_package(storage: Storage, peer_address: str) -> dict | None:
    raw_mkid = await storage.get(f"{_LATEST_PREFIX}{peer_address}")
    if raw_mkid is None:
        return None
    master_key_id = raw_mkid.decode("utf-8")
    return await get_key_package_by_id(storage, peer_address, master_key_id)
