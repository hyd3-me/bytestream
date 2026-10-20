"""Inbox: orchestrate incoming message processing."""

# path: client/protocol/inbox.py

# --- Public API ---


async def handle_incoming_message(own_address: str, received: dict, transport) -> dict:
    pass
