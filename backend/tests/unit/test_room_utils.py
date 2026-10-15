"""Unit tests for app.room.utils."""

# path: backend/tests/unit/test_room_utils.py

# --- Imports ---

import pytest
from app.room import utils

# --- Tests ---


def test_sort_addresses_returns_sorted_pair():
    addr1 = "0xbbb"
    addr2 = "0xaaa"
    sorted1, sorted2 = utils.sort_addresses(addr1, addr2)
    assert sorted1 == "0xaaa"
    assert sorted2 == "0xbbb"


def test_get_dm_room_id_returns_deterministic_id():
    addr_a = "0xbbb"
    addr_b = "0xaaa"
    room_id = utils.get_dm_room_id(addr_a, addr_b)
    assert room_id == "dm:0xaaa:0xbbb"


def test_is_valid_eth_address_valid():
    assert utils.is_valid_eth_address("0x" + "1" * 40) is True
    assert utils.is_valid_eth_address("0x" + "a" * 40) is True
    valid_checksum = "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"
    assert utils.is_valid_eth_address(valid_checksum) is True


def test_is_valid_eth_address_invalid():
    assert utils.is_valid_eth_address("0x" + "1" * 39) is False  # too short
    assert (
        utils.is_valid_eth_address("1" * 40) is True
    )  # web3 accepts addresses without 0x
    assert utils.is_valid_eth_address("0x" + "g" * 40) is False  # invalid hex
    assert utils.is_valid_eth_address("0x" + "1" * 41) is False  # too long


def test_normalize_address_exists():
    assert hasattr(utils, "normalize_address")
    assert callable(utils.normalize_address)


def test_normalize_address_returns_lowercase():
    assert utils.normalize_address("0xAbCdEf") == "0xabcdef"
    assert utils.normalize_address("0xabcdef") == "0xabcdef"
    assert utils.normalize_address("0XABCDEF") == "0xabcdef"


def test_normalize_address_raises_on_non_string():
    with pytest.raises(TypeError):
        utils.normalize_address(None)
    with pytest.raises(TypeError):
        utils.normalize_address(123)
