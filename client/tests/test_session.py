"""Tests for ClientSession."""

# path: client/tests/test_session.py

# --- Imports ---

import pytest

from client import session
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
async def test_client_session_enters_connecting_state(mocker):
    mock_network = mocker.MagicMock()
    mock_network.__aenter__ = mocker.AsyncMock(return_value=mock_network)
    mock_network.__aexit__ = mocker.AsyncMock(return_value=None)
    mocker.patch("client.network.client.NetworkClient", return_value=mock_network)

    async with dict_storage.DictStorage() as storage:
        server_config = config.ServerConfig()
        session_obj = session.ClientSession(storage, server_config)

        async with session_obj:
            assert session_obj.state == session.SessionState.CONNECTING
