"""Tests for client/protocol/message."""

# path: client/tests/test_message.py

# --- Imports ---

from client.protocol import message


# --- Tests ---

def test_build_message_exists():
    assert hasattr(message, "build_message")
    assert callable(message.build_message)



def test_messaging_ready_provides_ready_state(messaging_ready):
    assert messaging_ready["alice"] == messaging_ready["alice"].lower()
    assert messaging_ready["bob"] == messaging_ready["bob"].lower()
    assert messaging_ready["room_id"].startswith("dm:")
    assert messaging_ready["alice_mkid"]
    assert messaging_ready["bob_mkid"]
    assert messaging_ready["alice_mkid"] != messaging_ready["bob_mkid"]
