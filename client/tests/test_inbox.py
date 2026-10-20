"""Tests for client/protocol/inbox."""

# path: client/tests/test_inbox.py

# --- Imports ---

from client.protocol import inbox


# --- Tests ---

def test_handle_incoming_message_exists():
    assert hasattr(inbox, "handle_incoming_message")
    assert callable(inbox.handle_incoming_message)
