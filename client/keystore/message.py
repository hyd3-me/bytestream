"""Message building and parsing for encrypted chat."""

# path: client/keystore/message.py

# --- Imports ---

# --- Public API ---


def build_message(
    own_address: str,
    peer_address: str,
    room_id: str,
    content: str,
    content_type: str = "text",
) -> dict:
    pass
