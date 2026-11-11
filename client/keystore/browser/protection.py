"""Account protection: PIN storage and verification."""

# path: client/keystore/browser/protection.py

# --- Imports ---

import hashlib
import hmac
import json
import secrets
import time

from client import utils
from client.storage.base import Storage

# --- Constants ---

PBKDF2_ITERATIONS = 600_000
MAX_ATTEMPTS = 3
LOCKOUT_SECONDS = 900

_PROTECTION_PREFIX = "keystore:protection:"
_ATTEMPTS_PREFIX = "keystore:attempts:"

# --- Public API ---


def _serialize_record(record: dict) -> bytes:
    data = record.copy()
    if "salt" in data:
        data["salt"] = utils.to_b64(data["salt"])
    if "hash" in data:
        data["hash"] = utils.to_b64(data["hash"])
    return json.dumps(data).encode("utf-8")


def _deserialize_record(raw: bytes) -> dict:
    data = json.loads(raw.decode("utf-8"))
    if "salt" in data:
        data["salt"] = utils.from_b64(data["salt"])
    if "hash" in data:
        data["hash"] = utils.from_b64(data["hash"])
    return data


async def get_protection_type(storage: Storage, eth_address: str) -> dict:
    raw = await storage.get(f"{_PROTECTION_PREFIX}{eth_address}")
    if raw is None:
        return {"type": "none"}
    return _deserialize_record(raw)


async def set_pin(storage: Storage, eth_address: str, pin: str) -> None:
    salt = secrets.token_bytes(16)
    pin_hash = hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
        dklen=32,
    )
    record = {"type": "pin", "salt": salt, "hash": pin_hash}
    await storage.set(f"{_PROTECTION_PREFIX}{eth_address}", _serialize_record(record))


async def verify_pin(storage: Storage, eth_address: str, pin: str) -> bool:
    if await is_locked(storage, eth_address):
        return False

    raw = await storage.get(f"{_PROTECTION_PREFIX}{eth_address}")
    if raw is None:
        return False

    record = _deserialize_record(raw)
    if record.get("type") != "pin":
        return False

    pin_hash = hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode("utf-8"),
        record["salt"],
        PBKDF2_ITERATIONS,
        dklen=32,
    )
    if hmac.compare_digest(pin_hash, record["hash"]):
        await storage.delete(f"{_ATTEMPTS_PREFIX}{eth_address}")
        return True

    raw_attempts = await storage.get(f"{_ATTEMPTS_PREFIX}{eth_address}")
    entry = (
        json.loads(raw_attempts.decode("utf-8"))
        if raw_attempts
        else {"count": 0, "last_attempt": 0.0}
    )

    entry["count"] += 1
    entry["last_attempt"] = time.time()
    if entry["count"] >= MAX_ATTEMPTS:
        entry["count"] = 0
        entry["locked_until"] = time.time() + LOCKOUT_SECONDS

    await storage.set(
        f"{_ATTEMPTS_PREFIX}{eth_address}", json.dumps(entry).encode("utf-8")
    )
    return False


async def is_locked(storage: Storage, eth_address: str) -> bool:
    raw = await storage.get(f"{_ATTEMPTS_PREFIX}{eth_address}")
    if raw is None:
        return False
    entry = json.loads(raw.decode("utf-8"))
    locked_until = entry.get("locked_until")
    if locked_until is None:
        return False
    return time.time() < locked_until


async def clear_protection(storage: Storage, eth_address: str) -> None:
    await storage.delete(f"{_ATTEMPTS_PREFIX}{eth_address}")
    await set_device_key_protection(storage, eth_address)


async def set_device_key_protection(storage: Storage, eth_address: str) -> None:
    record = {"type": "device_key"}
    await storage.set(
        f"{_PROTECTION_PREFIX}{eth_address}", json.dumps(record).encode("utf-8")
    )


async def derive_pin_key(storage: Storage, eth_address: str, pin: str) -> bytes | None:
    raw = await storage.get(f"{_PROTECTION_PREFIX}{eth_address}")
    if raw is None:
        return None
    record = _deserialize_record(raw)
    if record.get("type") != "pin":
        return None
    return hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode("utf-8"),
        record["salt"],
        PBKDF2_ITERATIONS,
        dklen=32,
    )
