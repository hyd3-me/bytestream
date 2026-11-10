"""Serialization of encrypted blobs (nonce + ciphertext)."""

# path: client/keystore/serialization.py

# --- Constants ---

NONCE_LENGTH = 12

# --- Public API ---


def pack_encrypted_blob(ciphertext: bytes, nonce: bytes) -> bytes:
    if len(nonce) != NONCE_LENGTH:
        raise ValueError(f"nonce must be exactly {NONCE_LENGTH} bytes")
    return nonce + ciphertext


def unpack_encrypted_blob(data: bytes) -> tuple[bytes, bytes]:
    if len(data) < NONCE_LENGTH:
        raise ValueError(f"blob must be at least {NONCE_LENGTH} bytes")
    return data[NONCE_LENGTH:], data[:NONCE_LENGTH]
