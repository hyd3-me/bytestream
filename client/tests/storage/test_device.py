"""Tests for device key verification."""

# path: client/tests/storage/test_device.py

# --- Imports ---

import pytest

from client.storage import sqlite, device

# --- Tests ---


def test_verify_kcv_returns_false_when_not_set():
    storage = sqlite.SQLiteStorage(":memory:")
    assert device.verify_kcv(storage, b"\x01" * 32) is False


def test_verify_kcv_returns_true_for_matching_key():
    storage = sqlite.SQLiteStorage(":memory:")
    device_key = b"\x01" * 32
    device.save_kcv(storage, device_key)
    assert device.verify_kcv(storage, device_key) is True


def test_verify_kcv_returns_false_for_mismatched_key():
    storage = sqlite.SQLiteStorage(":memory:")
    device.save_kcv(storage, b"\x01" * 32)
    assert device.verify_kcv(storage, b"\x02" * 32) is False
