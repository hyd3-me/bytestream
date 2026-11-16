"""Tests for ClientSession."""

# path: client/tests/test_session.py

# --- Imports ---

import pytest

from client import session
from client.keystore import account
from client.keystore.browser import packages as browser_packages
from client.keystore.tab import tab_state
from client.tests import helpers
from client.network import config
from client.storage import dict_storage

# --- Tests ---


@pytest.mark.asyncio
async def test_client_session_initial_state_is_disconnected():
    async with dict_storage.DictStorage() as storage:
        server_config = config.ServerConfig()
        session_obj = session.ClientSession(storage, server_config)
        assert session_obj.state == session.SessionState.DISCONNECTED


@pytest.mark.asyncio
async def test_client_session_enters_connected_state(mocker):
    mock_network = mocker.MagicMock()
    mock_network.__aenter__ = mocker.AsyncMock(return_value=mock_network)
    mock_network.__aexit__ = mocker.AsyncMock(return_value=None)
    mocker.patch("client.network.client.NetworkClient", return_value=mock_network)

    async with dict_storage.DictStorage() as storage:
        server_config = config.ServerConfig()
        session_obj = session.ClientSession(storage, server_config)

        async with session_obj:
            assert session_obj.state == session.SessionState.CONNECTED


@pytest.mark.asyncio
async def test_client_session_enters_error_state_on_connection_failure(mocker):
    mock_network = mocker.MagicMock()
    mock_network.__aenter__ = mocker.AsyncMock(
        side_effect=RuntimeError("Connection failed")
    )
    mock_network.__aexit__ = mocker.AsyncMock(return_value=None)
    mocker.patch("client.network.client.NetworkClient", return_value=mock_network)

    async with dict_storage.DictStorage() as storage:
        server_config = config.ServerConfig()
        session_obj = session.ClientSession(storage, server_config)

        with pytest.raises(RuntimeError, match="Connection failed"):
            async with session_obj:
                pass

        assert session_obj.state == session.SessionState.ERROR


@pytest.mark.asyncio
async def test_on_auth_challenge_signs_and_sends_response(
    mocker, test_account, mock_device_key
):
    async with dict_storage.DictStorage() as storage:
        async with helpers.LocalSignerProvider(test_account) as provider:
            await account.setup_new_account(storage, provider)

        mock_network = mocker.MagicMock()
        mock_network.__aenter__ = mocker.AsyncMock(return_value=mock_network)
        mock_network.__aexit__ = mocker.AsyncMock(return_value=None)
        mock_network.emit = mocker.AsyncMock()
        mocker.patch("client.network.client.NetworkClient", return_value=mock_network)

        server_config = config.ServerConfig()
        session_obj = session.ClientSession(storage, server_config)

        async with session_obj:
            await session_obj._on_auth_challenge({"challenge": "test_challenge"})

        mock_network.emit.assert_awaited_once()
        args = mock_network.emit.call_args
        assert args[0][0] == "auth_response"
        payload = args[0][1]

        address = tab_state.get_active_address()
        assert payload["address"] == address
        assert "signature" in payload
        assert isinstance(payload["signature"], str)
        assert payload["signature"]
        assert "package" in payload
        assert payload["package"]["eth_address"] == address


@pytest.mark.asyncio
async def test_on_auth_ok_sets_authenticated_state(mocker):
    async with dict_storage.DictStorage() as storage:
        mock_network = mocker.MagicMock()
        mock_network.__aenter__ = mocker.AsyncMock(return_value=mock_network)
        mock_network.__aexit__ = mocker.AsyncMock(return_value=None)
        mock_network.emit = mocker.AsyncMock()
        mocker.patch("client.network.client.NetworkClient", return_value=mock_network)

        server_config = config.ServerConfig()
        session_obj = session.ClientSession(storage, server_config)

        async with session_obj:
            await session_obj._on_auth_ok()
            assert session_obj.state == session.SessionState.AUTHENTICATED
            assert session_obj.authenticated_event.is_set()
