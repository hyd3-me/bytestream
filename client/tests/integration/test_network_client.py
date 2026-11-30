"""Integration test for ClientSession authentication."""

# path: client/tests/integration/test_network_client.py

# --- Imports ---

import pytest

from client import session

# --- Tests ---


@pytest.mark.asyncio
async def test_network_client_authenticates(integration_client_session):
    async with integration_client_session:
        integration_client_session.start_connecting()
        await integration_client_session.wait_authenticated(timeout=5)
        assert integration_client_session.state == session.SessionState.AUTHENTICATED
