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
async def test_client_session_initial_state_is_disconnected(client_session):
    assert client_session.state == session.SessionState.DISCONNECTED


@pytest.mark.asyncio
async def test_client_session_enters_connecting_state(client_session):
    async with client_session:
        assert client_session.state == session.SessionState.CONNECTING


@pytest.mark.asyncio
async def test_client_session_enters_error_state_on_connection_failure(
    client_session, mock_network_client
):
    error_msg = "Connection failed"
    mock_network_client.__aenter__.side_effect = RuntimeError(error_msg)

    async with client_session:
        with pytest.raises(RuntimeError, match=error_msg):
            await client_session.wait_connected()
        assert client_session.state == session.SessionState.ERROR


@pytest.mark.asyncio
async def test_on_auth_challenge_signs_and_sends_response(
    client_session, mock_network_client, test_account, mock_device_key
):
    async with helpers.LocalSignerProvider(test_account) as provider:
        await account.setup_new_account(client_session.storage, provider)

    async with client_session:
        await client_session._on_auth_challenge({"challenge": "test_challenge"})

    mock_network_client.emit.assert_awaited_once()
    args = mock_network_client.emit.call_args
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
async def test_on_auth_ok_sets_authenticated_state(client_session):
    async with client_session:
        await client_session._on_auth_ok()
        assert client_session.state == session.SessionState.AUTHENTICATED
        assert client_session.authenticated_event.is_set()
