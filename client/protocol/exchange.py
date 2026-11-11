"""Key exchange protocol: request, response, and processing."""

# path: client/protocol/exchange.py

# --- Imports ---

import base64

import client.crypto as crypto
import client.utils as utils
from client.protocol import package_ops
from client.keystore.browser import packages as browser_packages
from client.keystore.tab import tab_state
from client.storage.base import Storage

# --- Public API ---


async def ensure_peer_key_package(
    storage: Storage, own_address: str, peer_address: str
) -> dict | None:
    peer_address = utils.normalize_address(peer_address)
    package = await browser_packages.get_peer_key_package(storage, peer_address)
    if package:
        return {"action": "use_cached", "package": package}
    return None


async def build_key_exchange_request(
    storage: Storage,
    own_address: str,
    peer_address: str,
    room_id: str,
    requested_master_key_id: str = "current",
) -> dict:
    request_id = crypto.build_message_id(
        crypto.generate_timestamp(), crypto.generate_nonce()
    )
    own_package = await tab_state.get_current_key_package(storage, own_address)
    return {
        "type": "key_exchange_request",
        "request_id": base64.b64encode(request_id).decode("ascii"),
        "sender_address": own_address,
        "room_id": room_id,
        "requested_master_key_id": requested_master_key_id,
        "sender_package": own_package,
    }


async def handle_key_exchange_request(
    storage: Storage, message: dict, own_address: str
) -> dict:
    if message.get("type") != "key_exchange_request":
        return {}
    sender_package = message.get("sender_package")
    if not sender_package:
        return {}
    if not package_ops.verify_key_package(sender_package):
        return {}
    if sender_package["eth_address"] != message.get("sender_address").lower():
        return {}

    await browser_packages.store_key_package(storage, sender_package)
    own_package = await tab_state.get_current_key_package(storage, own_address)

    return {
        "type": "key_exchange_response",
        "request_id": message["request_id"],
        "sender_address": own_address,
        "package": own_package,
    }


async def handle_key_exchange_response(
    storage: Storage, response: dict, own_address: str
) -> dict | None:
    if response.get("type") != "key_exchange_response":
        return None
    package = response.get("package")
    if not package:
        return None
    if not package_ops.verify_key_package(package):
        return None
    if package["eth_address"] != response.get("sender_address").lower():
        return None

    await browser_packages.store_key_package(storage, package)
    return package
