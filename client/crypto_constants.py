"""Crypto constants: HKDF salts and info strings, fixed message."""

# path: client/crypto_constants.py

# --- Constants ---

KEY_LENGTH = 32
MASTER_KEY_SALT = b"bytestream_salt_v1"
X25519_SALT = b"bytestream_x25519_salt_v1"
ED25519_SALT = b"bytestream_ed25519_salt_v1"
MASTER_KEY_INFO = b"master_key"
X25519_INFO = b"x25519"
ED25519_INFO = b"ed25519"
FIXED_MESSAGE = "Bytestream v1: Generate messaging keys for this device."
AES_SALT = b"bytestream_aes_salt_v1"
AES_INFO = b"aes_gcm_key"

ALLOWED_MESSAGE_TYPES = frozenset({"text"})
