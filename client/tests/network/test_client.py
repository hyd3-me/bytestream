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
async def test_network_client_connect(mock_sio):
    async with client.NetworkClient() as nc:
        assert nc.state == types.ConnectionState.DISCONNECTED
        await nc.connect()
        mock_sio.connect.assert_awaited_once()

    mock_sio.disconnect.assert_awaited_once()


@pytest.mark.asyncio
async def test_network_client_uses_server_config_url(mock_sio):
    server_config = config.ServerConfig(url="https://custom.server.app")
    network_client = client.NetworkClient(config=server_config)

    async with network_client:
        await network_client.connect()

    mock_sio.connect.assert_awaited_once_with(
        "https://custom.server.app/", transports=["websocket"]
    )


@pytest.mark.asyncio
async def test_network_client_registers_handlers_before_connect(mock_sio):
    async def handler(data):
        pass

    network_client = client.NetworkClient(handlers={"auth_challenge": handler})

    async with network_client:
        await network_client.connect()
        mock_sio.on.assert_any_call("auth_challenge", handler)
        mock_sio.connect.assert_awaited_once()


@pytest.mark.asyncio
async def test_network_client_initial_state_is_disconnected(mock_sio):
    async with client.NetworkClient() as network_client:
        assert network_client.state == types.ConnectionState.DISCONNECTED


@pytest.mark.asyncio
async def test_state_is_connecting_when_connect_starts(mock_sio):
    async with client.NetworkClient() as nc:
        await nc.connect()
        assert nc.state == types.ConnectionState.CONNECTING


@pytest.mark.asyncio
async def test_on_connect_sets_connected_state(mock_sio):
    async with client.NetworkClient() as nc:
        await nc._on_connect()
        assert nc.state == types.ConnectionState.CONNECTED
        assert nc.connected_event.is_set()


@pytest.mark.asyncio
async def test_on_disconnected_clears_state_and_event(mock_sio):
    async with client.NetworkClient() as nc:
        await nc._on_connect()

        await nc._on_disconnected()

        assert nc.state == types.ConnectionState.DISCONNECTED
        assert not nc.connected_event.is_set()


@pytest.mark.asyncio
async def test_network_client_on_registers_handler(mock_sio):
    async def handler(data):
        pass

    async with client.NetworkClient() as nc:
        nc.on("custom_event", handler)

    mock_sio.on.assert_any_call("custom_event", handler)

@pytest.mark.asyncio
async def test_state_change_notifies_subscriber(mock_sio):
    received = []

    async with client.NetworkClient() as nc:
        nc.on_state_change(received.append)
        await nc.connect()
        assert received == [types.ConnectionState.CONNECTING]

@pytest.mark.asyncio
async def test_same_state_does_not_notify_subscriber(mock_sio):
    received = []

    async with client.NetworkClient() as nc:
        nc.on_state_change(received.append)
        await nc.connect()
        await nc.connect()
        assert received == [types.ConnectionState.CONNECTING]

@pytest.mark.asyncio
async def test_on_connect_notifies_subscriber(mock_sio):
    received = []

    async with client.NetworkClient() as nc:
        nc.on_state_change(received.append)
        await nc._on_connect()
        assert received == [types.ConnectionState.CONNECTED]

@pytest.mark.asyncio
async def test_on_disconnected_notifies_subscriber(mock_sio):
    received = []

    async with client.NetworkClient() as nc:
        await nc._on_connect()
        nc.on_state_change(received.append)
        await nc._on_disconnected()
        assert received == [types.ConnectionState.DISCONNECTED]

@pytest.mark.asyncio
async def test_connect_failure_notifies_error_state(mock_sio):
    received = []
    mock_sio.connect.side_effect = RuntimeError("connection refused")

    async with client.NetworkClient() as nc:
        nc.on_state_change(received.append)
        with pytest.raises(RuntimeError):
            await nc.connect()
        assert received == [
            types.ConnectionState.CONNECTING,
            types.ConnectionState.ERROR,
        ]

@pytest.mark.asyncio
async def test_all_subscribers_notified(mock_sio):
    first = []
    second = []

    async with client.NetworkClient() as nc:
        nc.on_state_change(first.append)
        nc.on_state_change(second.append)
        await nc.connect()
        assert first == [types.ConnectionState.CONNECTING]
        assert second == [types.ConnectionState.CONNECTING]
