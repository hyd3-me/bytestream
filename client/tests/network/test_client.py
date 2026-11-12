"""Tests for NetworkClient."""

# path: client/tests/network/test_client.py

# --- Imports ---

from client.network import client, types

# --- Tests ---


def test_network_client_defaults_to_internet():
    network_client = client.NetworkClient()

    assert network_client.connection_type == types.ConnectionType.INTERNET
