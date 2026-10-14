"""Shared client utilities."""

# path: client/utils.py

# --- Public API ---


def get_dm_room_id(addr1: str, addr2: str) -> str:
    a, b = sorted([addr1, addr2])
    return f"dm:{a}:{b}"
