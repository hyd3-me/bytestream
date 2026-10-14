"""Tests for client/utils."""

# path: client/tests/test_utils.py

# --- Imports ---

from client import utils


# --- Tests ---

def test_get_dm_room_id_exists():
    assert hasattr(utils, "get_dm_room_id")
    assert callable(utils.get_dm_room_id)
