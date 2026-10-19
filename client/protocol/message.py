"""Message building and parsing for encrypted chat."""

# path: client/protocol/message.py

# --- Imports ---

import base64

import client.crypto as crypto
from client.keystore.browser import packages as browser_packages
from client.keystore.browser import secrets as keystore_secrets
from client.keystore.memory import session
from client.keystore.tab import tab_state

# --- Public API ---


def build_message(
    own_address: str,
    peer_address: str,
    room_id: str,
    content: str,
    content_type: str = "text",
) -> dict:
    secret = keystore_secrets.derive_and_store_secret(own_address, peer_address)
    if secret is None:
        return {}
    aes_key = secret["aes_key"]

    own_mkid = tab_state.get_current_master_key_id(own_address)
    peer_package = browser_packages.get_peer_key_package(peer_address)
    if own_mkid is None or peer_package is None:
        return {}
    peer_mkid = peer_package["master_key_id"]

    own_keys = session.get_session_keys(own_address, own_mkid)

    message_id = crypto.build_message_id(
        crypto.generate_timestamp(), crypto.generate_nonce()
    )
    content_bytes = content.encode("utf-8")
    content_hash = crypto.compute_content_hash(message_id, content_bytes)

    payload = crypto.build_sign_payload(
        own_address, room_id, message_id, content_hash
    )
    signature = crypto.sign_payload(own_keys["ed25519_private"], payload)

    ciphertext = crypto.encrypt_message(aes_key, content_bytes, message_id[-12:])

    pair = keystore_secrets.build_master_key_id_pair(own_mkid, peer_mkid)

    return {
        "room_id": room_id,
        "type": content_type,
        "content": base64.b64encode(ciphertext).decode("ascii"),
        "message_id": base64.b64encode(message_id).decode("ascii"),
        "content_hash": base64.b64encode(content_hash).decode("ascii"),
        "signature": base64.b64encode(signature).decode("ascii"),
        "sender_address": own_address,
        "sender_master_key_id": own_mkid,
        "master_key_id_pair": pair,
        "is_encrypted": True,
    }


def parse_message(own_address: str, received: dict) -> dict | None:
    pass
