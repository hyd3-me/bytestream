"""Tests for network connection types."""

# path: client/tests/network/test_types.py

# --- Imports ---

from client.network import types

# --- Tests ---


def test_connection_type_internet_exists():
    assert hasattr(types, "ConnectionType")
    assert types.ConnectionType.INTERNET.value == "internet"


def test_connection_state_disconnected():
    assert types.ConnectionState.DISCONNECTED.value == "disconnected"
