"""Tests for client/keystore/message."""

# path: client/tests/test_message.py

# --- Imports ---

from client.keystore import message


# --- Tests ---

def test_build_message_exists():
    assert hasattr(message, "build_message")
    assert callable(message.build_message)
