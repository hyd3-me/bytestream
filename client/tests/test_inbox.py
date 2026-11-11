"""Tests for client/protocol/inbox."""

# path: client/tests/test_inbox.py

# --- Imports ---

import pytest

from client.keystore.browser import packages as browser_packages
from client.protocol import inbox, message

# --- Tests ---


def test_handle_incoming_message_exists():
    assert hasattr(inbox, "handle_incoming_message")
    assert callable(inbox.handle_incoming_message)


@pytest.mark.asyncio
async def test_handle_incoming_message_fetches_missing_package(messaging_ready):
    from client.storage import dict_storage
    alice = messaging_ready["alice"]
    bob = messaging_ready["bob"]
    room_id = messaging_ready["room_id"]
    alice_mkid = messaging_ready["alice_mkid"]

    outbound = message.build_message(alice, bob, room_id, "Hello, Bob!")

    async with dict_storage.DictStorage() as storage:
        alice_package = await browser_packages.get_key_package_by_id(storage, alice, alice_mkid)
        assert alice_package is not None

        await browser_packages.clear_packages(storage, alice)

        async def fake_transport(request):
            assert request["type"] == "key_exchange_request"
            assert request["requested_master_key_id"] == alice_mkid
            return {
                "type": "key_exchange_response",
                "request_id": request["request_id"],
                "sender_address": alice,
                "package": alice_package,
            }

        result = await inbox.handle_incoming_message(storage, bob, outbound, fake_transport)

    assert result["status"] == "ok"
    assert result["content"] == "Hello, Bob!"
