"""Serialization of encrypted blobs (nonce + ciphertext)."""

# path: client/keystore/serialization.py

# --- Constants ---

NONCE_LENGTH = 12

# --- Public API ---


def pack_encrypted_blob(ciphertext: bytes, nonce: bytes) -> bytes:
    pass


def unpack_encrypted_blob(data: bytes) -> tuple[bytes, bytes]:
    pass
