"""Tab-scoped state: known addresses and current key/package pointers."""

# path: client/keystore/tab/tab_state.py

# --- Imports ---

import client.utils as utils
from client.storage.base import Storage
from client.keystore.browser import packages as browser_packages

# --- Storage ---

_active_address = None

# --- Public API ---


async def list_known_addresses(storage: Storage) -> list[str]:
    keys = await storage.keys("keystore:tab_state:mkid:")
    return [k.split(":")[-1] for k in keys]


async def set_current_master_key_id(
    storage: Storage, eth_address: str, master_key_id: str
) -> None:
    await storage.set(
        f"keystore:tab_state:mkid:{eth_address}", master_key_id.encode("utf-8")
    )


async def get_current_master_key_id(storage: Storage, eth_address: str) -> str | None:
    raw = await storage.get(f"keystore:tab_state:mkid:{eth_address}")
    return raw.decode("utf-8") if raw else None


async def get_current_key_package(storage: Storage, eth_address: str) -> dict:
    master_key_id = await get_current_master_key_id(storage, eth_address)
    if master_key_id is None:
        raise ValueError("No current key package")
    package = await browser_packages.get_key_package_by_id(
        storage, eth_address, master_key_id
    )
    if package is None:
        raise ValueError("Current package not found")
    return package


async def get_key_package(
    storage: Storage, eth_address: str, master_key_id: str = "current"
):
    if master_key_id == "current":
        try:
            return await get_current_key_package(storage, eth_address)
        except ValueError:
            return None
    return await browser_packages.get_key_package_by_id(
        storage, eth_address, master_key_id
    )


def set_active_address(eth_address: str) -> None:
    global _active_address
    _active_address = utils.normalize_address(eth_address)


def get_active_address() -> str | None:
    return _active_address
