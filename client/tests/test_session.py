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
