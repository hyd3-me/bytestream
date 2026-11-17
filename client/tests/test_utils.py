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


def test_is_valid_eth_address_valid():
    assert utils.is_valid_eth_address("0x" + "1" * 40) is True
    assert utils.is_valid_eth_address("0x" + "a" * 40) is True
    valid_checksum = "0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed"
    assert utils.is_valid_eth_address(valid_checksum) is True


def test_is_valid_eth_address_invalid():
    assert utils.is_valid_eth_address("0x" + "1" * 39) is False
    assert utils.is_valid_eth_address("0x" + "g" * 40) is False
    assert utils.is_valid_eth_address("0x" + "1" * 41) is False


def test_to_b64_encodes_bytes_to_base64_string():
    from client.utils import to_b64

    assert to_b64(b"\x01\x02") == "AQI="


def test_from_b64_decodes_base64_string_to_bytes():
    from client.utils import from_b64

    assert from_b64("AQI=") == b"\x01\x02"


def test_secure_zero_zeroes_bytearray():
    secret = b"secret_data"
    data = bytearray(secret)
    utils.secure_zero(data)
    assert data == bytearray(len(secret))


def test_secure_zero_rejects_bytes():
    with pytest.raises(TypeError, match="secure_zero requires bytearray"):
        utils.secure_zero(b"secret_data")
