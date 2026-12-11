import asyncio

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
async def test_client_session_initial_state_is_not_authenticated(client_session):
    assert client_session.state == session.SessionState.NOT_AUTHENTICATED


@pytest.mark.asyncio
async def test_client_session_records_connect_error(
    client_session, mock_network_client
):
    error_msg = "Connection failed"
    mock_network_client.connect.side_effect = RuntimeError(error_msg)

    async with client_session:
        client_session._connect_task = asyncio.create_task(
            client_session._connect_and_auth()
        )
        await client_session._connect_task

        with pytest.raises(RuntimeError, match=error_msg):
            await client_session.wait_connected()
        assert client_session.state == session.SessionState.NOT_AUTHENTICATED
        assert isinstance(client_session._connect_error, RuntimeError)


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


def test_session_state_only_auth_states():
    names = {s.name for s in session.SessionState}
    assert names == {"NOT_AUTHENTICATED", "AUTHENTICATING", "AUTHENTICATED", "ERROR"}


@pytest.mark.asyncio
async def test_on_auth_ok_notifies_subscriber(client_session):
    received = []

    async with client_session:
        client_session.on_state_change(received.append)
        await client_session._on_auth_ok()
        assert received == [session.SessionState.AUTHENTICATED]


@pytest.mark.asyncio
async def test_on_auth_challenge_notifies_authenticating(
    client_session, mock_network_client, test_account, mock_device_key
):
    async with helpers.LocalSignerProvider(test_account) as provider:
        await account.setup_new_account(client_session.storage, provider)

    received = []
    async with client_session:
        client_session.on_state_change(received.append)
        await client_session._on_auth_challenge({"challenge": "test_challenge"})
        assert received == [session.SessionState.AUTHENTICATING]


@pytest.mark.asyncio
async def test_exit_after_auth_notifies_not_authenticated(client_session):
    received = []

    async with client_session:
        await client_session._on_auth_ok()
        client_session.on_state_change(received.append)

    assert received == [session.SessionState.NOT_AUTHENTICATED]


@pytest.mark.asyncio
async def test_open_session_returns_client_session():
    """open_session returns ClientSession with correct components."""
    cfg = config.ClientConfig(debug=True)

    async with session.open_session(cfg) as sess:
        assert isinstance(sess, session.ClientSession)
        assert hasattr(sess, "default_transport")
        assert hasattr(sess, "storage")


@pytest.mark.asyncio
async def test_start_connecting_initiates_connection(
    client_session, mock_network_client
):
    async with client_session:
        client_session.start_connecting()
        await client_session.wait_connected()
        mock_network_client.connect.assert_awaited_once()
