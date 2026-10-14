"""Shared client utilities."""

# path: client/utils.py

# --- Public API ---


def get_dm_room_id(addr1: str, addr2: str) -> str:
    return "dm:" + ":".join(sorted([addr1, addr2]))


def normalize_address(address: str) -> str:
    return address.lower()
