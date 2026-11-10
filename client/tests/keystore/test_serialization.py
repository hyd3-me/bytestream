"""Tests for encrypted blob serialization."""

# path: client/tests/keystore/test_serialization.py

# --- Imports ---

from client.keystore import serialization

# --- Tests ---


def test_pack_unpack_roundtrip():
    ciphertext = b"encrypted_data_here"
    nonce = b"123456789012"

    packed = serialization.pack_encrypted_blob(ciphertext, nonce)
    unpacked_ct, unpacked_nonce = serialization.unpack_encrypted_blob(packed)

    assert unpacked_ct == ciphertext
    assert unpacked_nonce == nonce
