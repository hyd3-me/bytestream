"""Tests for NetworkClient."""

# path: client/tests/network/test_client.py

# --- Imports ---

import pytest

from client.network import client, config, types

# --- Tests ---


def test_network_client_defaults_to_internet():
    network_client = client.NetworkClient()

    assert network_client.config.connection_type == types.ConnectionType.INTERNET


@pytest.mark.asyncio
async def test_network_client_connect(mocker):
    mock_sio_instance = mocker.MagicMock()
    mock_sio_instance.connect = mocker.AsyncMock()
    mock_sio_instance.disconnect = mocker.AsyncMock()
    mock_sio_instance.emit = mocker.AsyncMock()
    mocker.patch("socketio.AsyncClient", return_value=mock_sio_instance)

    network_client = client.NetworkClient()
    mock_sio_instance.connect.side_effect = (
        lambda *a, **kw: network_client.connected_event.set()
    )

    async with network_client as nc:
        assert nc is network_client
        mock_sio_instance.connect.assert_awaited_once()

    mock_sio_instance.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_network_client_uses_server_config_url(mocker):
    mock_sio_instance = mocker.MagicMock()
    mock_sio_instance.connect = mocker.AsyncMock()
    mock_sio_instance.disconnect = mocker.AsyncMock()
    mocker.patch("socketio.AsyncClient", return_value=mock_sio_instance)

    server_config = config.ServerConfig(url="https://custom.server.app")
    network_client = client.NetworkClient(config=server_config)
    mock_sio_instance.connect.side_effect = (
        lambda *a, **kw: network_client.connected_event.set()
    )

    async with network_client:
        pass

    mock_sio_instance.connect.assert_awaited_once_with(
        "https://custom.server.app/", transports=["websocket"]
    )


@pytest.mark.asyncio
async def test_network_client_registers_handlers_before_connect(mocker):
    mock_sio_instance = mocker.MagicMock()
    mock_sio_instance.connect = mocker.AsyncMock()
    mock_sio_instance.disconnect = mocker.AsyncMock()
    mocker.patch("socketio.AsyncClient", return_value=mock_sio_instance)

    async def handler(data):
        pass

    network_client = client.NetworkClient(handlers={"auth_challenge": handler})
    mock_sio_instance.connect.side_effect = (
        lambda *a, **kw: network_client.connected_event.set()
    )

    async with network_client:
        mock_sio_instance.on.assert_any_call("auth_challenge", handler)
        mock_sio_instance.connect.assert_awaited_once()


@pytest.mark.asyncio
async def test_network_client_initial_state_is_disconnected(mocker):
    mock_sio = mocker.MagicMock()
    mock_sio.connect = mocker.AsyncMock()
    mock_sio.disconnect = mocker.AsyncMock()
    mocker.patch("socketio.AsyncClient", return_value=mock_sio)

    network_client = client.NetworkClient()

    async with network_client:
        assert network_client.state == types.ConnectionState.DISCONNECTED
