"""Message building and parsing for encrypted chat."""

# path: client/protocol/message.py

# --- Imports ---

import base64

from cryptography.exceptions import InvalidTag

import client.crypto as crypto
import client.crypto_constants as constants
from client.keystore.browser import packages as browser_packages
from client.keystore.browser import secrets as keystore_secrets
from client.keystore.memory import session
from client.keystore.tab import tab_state
from client.storage.base import Storage

# --- Public API ---


async def build_message(
    storage: Storage,
    own_address: str,
    peer_address: str,
    room_id: str,
    content: str,
    content_type: str = "text",
    encrypted: bool = True,
) -> dict:
    secret = await keystore_secrets.derive_and_store_secret(
        storage, own_address, peer_address
    )
    if secret is None:
        return {}
    aes_key = secret["aes_key"]

    own_mkid = await tab_state.get_current_master_key_id(storage, own_address)
    peer_package = await browser_packages.get_peer_key_package(storage, peer_address)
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
        own_address,
        room_id,
        message_id,
        content_hash,
        content_type,
        encrypted,
    )
    signature = crypto.sign_payload(own_keys["ed25519_private"], payload)

    if encrypted:
        ciphertext = crypto.encrypt_message(aes_key, content_bytes, message_id[-12:])
        content_field = base64.b64encode(ciphertext).decode("ascii")
    else:
        content_field = content

    pair = keystore_secrets.build_master_key_id_pair(own_mkid, peer_mkid)

    return {
        "room_id": room_id,
        "type": content_type,
        "content": content_field,
        "message_id": base64.b64encode(message_id).decode("ascii"),
        "content_hash": base64.b64encode(content_hash).decode("ascii"),
        "signature": base64.b64encode(signature).decode("ascii"),
        "sender_address": own_address,
        "sender_master_key_id": own_mkid,
        "master_key_id_pair": pair,
        "is_encrypted": encrypted,
    }


async def parse_message(storage: Storage, own_address: str, received: dict) -> dict:
    if received.get("type") not in constants.ALLOWED_MESSAGE_TYPES:
        return {"status": "invalid", "reason": "unsupported_type"}
    sender_address = received.get("sender_address")
    sender_mkid = received.get("sender_master_key_id")
    pair = received.get("master_key_id_pair")
    room_id = received.get("room_id")
    if not sender_address or not sender_mkid or not pair or not room_id:
        return {"status": "invalid", "reason": "missing_fields"}

    peer_package = await browser_packages.get_key_package_by_id(
        storage, sender_address, sender_mkid
    )
    if peer_package is None:
        return {
            "status": "need_package",
            "sender_address": sender_address,
            "sender_mkid": sender_mkid,
        }

    ed25519_public = crypto.load_ed25519_public_key(peer_package["ed25519_public_key"])

    message_id = base64.b64decode(received["message_id"])
    content_hash = base64.b64decode(received["content_hash"])
    signature = base64.b64decode(received["signature"])

    payload = crypto.build_sign_payload(
        sender_address,
        room_id,
        message_id,
        content_hash,
        received["type"],
        received["is_encrypted"],
    )
    if not crypto.verify_payload(ed25519_public, payload, signature):
        return {"status": "invalid", "reason": "bad_signature"}

    pair_parts = pair.split(":")
    if sender_mkid not in pair_parts:
        return {"status": "invalid", "reason": "sender_mkid_not_in_pair"}

    if received["is_encrypted"]:
        own_mkid = pair_parts[0] if pair_parts[1] == sender_mkid else pair_parts[1]
        secret = await keystore_secrets.get_secret(pair)
        if secret is None:
            secret = await keystore_secrets.derive_and_store_secret(
                storage,
                own_address,
                sender_address,
                own_mkid=own_mkid,
                peer_mkid=sender_mkid,
            )
            if secret is None:
                return {"status": "error", "reason": "cannot_derive_secret"}

        ciphertext = base64.b64decode(received["content"])
        try:
            plaintext = crypto.decrypt_message(
                secret["aes_key"], ciphertext, message_id[-12:]
            )
        except InvalidTag:
            return {"status": "invalid", "reason": "decryption_failed"}
    else:
        plaintext = received["content"].encode("utf-8")

    if crypto.compute_content_hash(message_id, plaintext) != content_hash:
        return {"status": "invalid", "reason": "bad_content_hash"}

    return {
        "status": "ok",
        "room_id": room_id,
        "type": received["type"],
        "content": plaintext.decode("utf-8"),
        "sender_address": sender_address,
    }
