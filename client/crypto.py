"""Cryptographic primitives: HKDF, X25519/Ed25519, ECDH, AES-GCM, hashing."""

# path: client/crypto.py

# --- Imports ---

import base64
import hashlib
import secrets
import struct
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import client.crypto_constants as constants

# --- Public API ---


def derive_master_key(signature_bytes: bytes) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=constants.KEY_LENGTH,
        salt=constants.MASTER_KEY_SALT,
        info=constants.MASTER_KEY_INFO,
    )
    return bytearray(hkdf.derive(signature_bytes))


def derive_x25519_keypair(master_key: bytes):
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=constants.KEY_LENGTH,
        salt=constants.X25519_SALT,
        info=constants.X25519_INFO,
    )
    private_bytes = hkdf.derive(master_key)
    private_key = x25519.X25519PrivateKey.from_private_bytes(private_bytes)
    public_key = private_key.public_key()
    return private_key, public_key


def derive_ed25519_keypair(master_key: bytes):
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=constants.KEY_LENGTH,
        salt=constants.ED25519_SALT,
        info=constants.ED25519_INFO,
    )
    private_bytes = hkdf.derive(master_key)
    private_key = ed25519.Ed25519PrivateKey.from_private_bytes(private_bytes)
    public_key = private_key.public_key()
    return private_key, public_key


def compute_shared_secret(private_key, peer_public_key) -> bytes:
    return private_key.exchange(peer_public_key)


def encrypt_message(key: bytes, plaintext: bytes, nonce: bytes) -> bytes:
    aesgcm = AESGCM(key)
    return aesgcm.encrypt(nonce, plaintext, None)


def decrypt_message(key: bytes, ciphertext: bytes, nonce: bytes) -> bytes:
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None)


def generate_timestamp() -> int:
    return time.time_ns() // 1_000_000


def generate_nonce() -> bytes:
    return secrets.token_bytes(12)


def build_message_id(timestamp: int, nonce: bytes) -> bytes:
    return struct.pack(">Q", timestamp) + nonce


def compute_content_hash(message_id: bytes, content: bytes) -> bytes:
    if not message_id:
        raise ValueError("message_id must not be empty")
    if not content:
        raise ValueError("content must not be empty")
    if not isinstance(message_id, bytes):
        raise TypeError("message_id must be bytes")
    if not isinstance(content, bytes):
        raise TypeError("content must be bytes")
    return hashlib.sha256(message_id + content).digest()


def build_sign_payload(
    sender_address: str,
    room_id: str,
    message_id: bytes,
    content_hash: bytes,
    content_type: str,
    is_encrypted: bool,
) -> bytes:
    return b"".join(
        [
            sender_address.encode(),
            room_id.encode(),
            message_id,
            content_hash,
            content_type.encode(),
            b"\x01" if is_encrypted else b"\x00",
        ]
    )


def sign_payload(private_key, payload: bytes) -> bytes:
    return private_key.sign(payload)


def verify_payload(public_key, payload: bytes, signature: bytes) -> bool:
    try:
        public_key.verify(signature, payload)
        return True
    except InvalidSignature:
        return False


def derive_aes_key(shared_secret: bytes) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=constants.KEY_LENGTH,
        salt=constants.AES_SALT,
        info=constants.AES_INFO,
    )
    return hkdf.derive(shared_secret)


def load_x25519_public_key(public_key_b64: str):
    raw = base64.b64decode(public_key_b64)
    return x25519.X25519PublicKey.from_public_bytes(raw)


def compute_master_key_id(x25519_public_key, ed25519_public_key) -> bytes:
    raw = x25519_public_key.public_bytes_raw() + ed25519_public_key.public_bytes_raw()
    return hashlib.sha256(raw).digest()


def load_ed25519_public_key(public_key_b64: str):
    raw = base64.b64decode(public_key_b64)
    return ed25519.Ed25519PublicKey.from_public_bytes(raw)
