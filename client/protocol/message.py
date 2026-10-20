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
    if received.get("type") != "text":
        return None
    if not received.get("is_encrypted"):
        return None

    sender_address = received.get("sender_address")
    sender_mkid = received.get("sender_master_key_id")
    pair = received.get("master_key_id_pair")
    if not sender_address or not sender_mkid or not pair:
        return None

    peer_package = browser_packages.get_key_package_by_id(sender_address, sender_mkid)
    if peer_package is None:
        return None

    ed25519_public = crypto.load_ed25519_public_key(peer_package["ed25519_public_key"])

    message_id = base64.b64decode(received["message_id"])
    content_hash = base64.b64decode(received["content_hash"])
    signature = base64.b64decode(received["signature"])

    payload = crypto.build_sign_payload(
        sender_address, received["room_id"], message_id, content_hash
    )
    if not crypto.verify_payload(ed25519_public, payload, signature):
        return None

    secret = keystore_secrets.get_secret(pair)
    if secret is None:
        return None

    ciphertext = base64.b64decode(received["content"])
    plaintext = crypto.decrypt_message(secret["aes_key"], ciphertext, message_id[-12:])

    if crypto.compute_content_hash(message_id, plaintext) != content_hash:
        return None

    return {
        "room_id": received["room_id"],
        "type": received["type"],
        "content": plaintext.decode("utf-8"),
        "sender_address": sender_address,
    }
