"""Integration test for ClientSession authentication."""

# path: client/tests/integration/test_network_client.py

# --- Imports ---

import asyncio
import pytest

from client import session
from client.network import config as network_config
from client.network import types

# --- Tests ---


@pytest.mark.asyncio
async def test_network_client_authenticates(integration_client_session):
    async with integration_client_session:
        integration_client_session.start_connecting()
        await integration_client_session.wait_authenticated(timeout=5)
        assert integration_client_session.state == session.SessionState.AUTHENTICATED


@pytest.mark.asyncio
async def test_open_session_connects_to_live_server(live_server):
    """Compass: open_session assembles components and connects to server."""
    config = network_config.ClientConfig(
        server=network_config.ServerConfig(url=live_server), debug=True
    )

    async with session.open_session(config) as sess:
        sess.start_connecting()
        await asyncio.wait_for(sess.default_transport.wait_connected(), timeout=5)
        assert sess.default_transport.state == types.ConnectionState.CONNECTED
