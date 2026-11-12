"""Inbox: orchestrate incoming message processing."""

# path: client/protocol/inbox.py

# --- Imports ---

from client.protocol import exchange, message
from client.storage.base import Storage

# --- Public API ---


async def handle_incoming_message(
    storage: Storage, own_address: str, received: dict, transport
) -> dict:
    result = await message.parse_message(storage, own_address, received)

    if result.get("status") == "need_package":
        request = await exchange.build_key_exchange_request(
            storage,
            own_address,
            result["sender_address"],
            received["room_id"],
            requested_master_key_id=result["sender_mkid"],
        )
        response = await transport(request)
        await exchange.handle_key_exchange_response(storage, response, own_address)
        result = await message.parse_message(storage, own_address, received)

    return result
