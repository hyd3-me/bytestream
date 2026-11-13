"""Integration test for NetworkClient authentication."""

# path: client/tests/integration/test_network_client.py

# --- Imports ---

import pytest

from client.keystore import account
from client.network import client, config
from client.storage import dict_storage
from client.tests import helpers

# --- Tests ---


@pytest.mark.asyncio
async def test_network_client_authenticates(
    live_server, test_account, mock_device_key
):
    async with dict_storage.DictStorage() as storage:
        async with helpers.LocalSignerProvider(test_account) as provider:
            await account.setup_new_account(storage, provider)

        server_config = config.ServerConfig(url=live_server)
        network_client = client.NetworkClient(config=server_config)

        async with network_client:
            await network_client.authenticate(storage)
