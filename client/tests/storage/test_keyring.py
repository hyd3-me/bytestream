"""Tests for keyring storage."""

# path: client/tests/storage/test_keyring.py

# --- Imports ---

import pytest

from client.storage import keyring

# --- Tests ---


@pytest.mark.asyncio
async def test_save_device_key_calls_keyring_set_password(mocker):
    mock_set = mocker.patch("keyring.set_password")
    device_key = b"\x01" * 32

    await keyring.save_device_key(device_key)

    mock_set.assert_called_once()
    args = mock_set.call_args.args
    assert args[0] == "bytestream"
    assert args[1] == "device_key"
    assert isinstance(args[2], str)


@pytest.mark.asyncio
async def test_load_device_key_decodes_base64_from_keyring(mocker):
    mocker.patch("keyring.get_password", return_value="AQI=")

    result = await keyring.load_device_key()

    assert result == b"\x01\x02"


@pytest.mark.asyncio
async def test_save_device_key_rejects_invalid_length():
    with pytest.raises(ValueError, match="device_key must be exactly 32 bytes"):
        await keyring.save_device_key(b"short")
