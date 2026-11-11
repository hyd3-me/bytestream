"""Tests for client/keystore/browser/device."""

# path: client/tests/browser/test_device.py

# --- Imports ---

import pytest

from client.keystore.browser import device

# --- Tests ---


def test_get_or_create_device_key_exists():
    assert hasattr(device, "get_or_create_device_key")
    assert callable(device.get_or_create_device_key)


@pytest.mark.asyncio
async def test_get_or_create_device_key_returns_stable_32_bytes(mocker):
    mock_load = mocker.patch(
        "client.storage.keyring.load_device_key", return_value=None
    )
    mock_save = mocker.patch("client.storage.keyring.save_device_key", new_callable=mocker.AsyncMock)

    key1 = await device.get_or_create_device_key()

    assert isinstance(key1, bytes)
    assert len(key1) == 32
    mock_load.assert_called_once()
    mock_save.assert_called_once_with(key1)
