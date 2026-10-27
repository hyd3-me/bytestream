"""Inbox: orchestrate incoming message processing."""

# path: client/protocol/inbox.py

from client.protocol import exchange, message

# --- Public API ---


async def handle_incoming_message(own_address: str, received: dict, transport) -> dict:
    result = message.parse_message(own_address, received)

    if result.get("status") == "need_package":
        request = exchange.build_key_exchange_request(
            own_address,
            result["sender_address"],
            received["room_id"],
            requested_master_key_id=result["sender_mkid"],
        )
        response = await transport(request)
        exchange.handle_key_exchange_response(response, own_address)
        result = message.parse_message(own_address, received)

    return result
