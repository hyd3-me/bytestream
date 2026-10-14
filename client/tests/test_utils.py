"""Tests for client/utils."""

# path: client/tests/test_utils.py

# --- Imports ---

import pytest

from client import utils


# --- Tests ---

def test_get_dm_room_id_exists():
    assert hasattr(utils, "get_dm_room_id")
    assert callable(utils.get_dm_room_id)


def test_get_dm_room_id_returns_deterministic_id():
    addr_a = "0xaaa"
    addr_b = "0xbbb"

    assert utils.get_dm_room_id(addr_a, addr_b) == "dm:0xaaa:0xbbb"
    assert utils.get_dm_room_id(addr_b, addr_a) == "dm:0xaaa:0xbbb"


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


def test_is_valid_eth_address_exists():
    assert hasattr(utils, "is_valid_eth_address")
    assert callable(utils.is_valid_eth_address)
