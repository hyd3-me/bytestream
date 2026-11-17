"""Shared client utilities."""

# path: client/utils.py

import base64

from web3 import Web3

# --- Public API ---


def get_dm_room_id(addr1: str, addr2: str) -> str:
    return "dm:" + ":".join(sorted([addr1, addr2]))


def normalize_address(address: str) -> str:
    if not isinstance(address, str):
        raise TypeError("address must be str")
    return address.lower()


def is_valid_eth_address(address: str) -> bool:
    return Web3.is_address(address)


def is_valid_eth_address(address: str) -> bool:
    return Web3.is_address(address)


def to_b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def from_b64(data: str) -> bytes:
    return base64.b64decode(data)


def secure_zero(data: bytearray) -> None:
    if not isinstance(data, bytearray):
        raise TypeError("secure_zero requires bytearray (mutable)")
    data[:] = b"\x00" * len(data)
