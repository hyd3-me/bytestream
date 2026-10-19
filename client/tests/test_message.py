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


def test_build_message_returns_expected_fields(messaging_ready):
    result = message.build_message(
        messaging_ready["alice"],
        messaging_ready["bob"],
        messaging_ready["room_id"],
        "Hello, Bob!",
    )

    assert set(result.keys()) == {
        "room_id",
        "type",
        "content",
        "message_id",
        "content_hash",
        "signature",
        "sender_address",
        "sender_master_key_id",
        "master_key_id_pair",
        "is_encrypted",
    }
