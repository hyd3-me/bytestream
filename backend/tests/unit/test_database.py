"""Unit tests for app.core.database."""

# path: backend/tests/unit/test_database.py

# --- Imports ---

import pytest

from app.core.database import DatabaseManager

# --- Tests ---


@pytest.mark.asyncio
async def test_get_conn_raises_when_pool_not_initialized():
    manager = DatabaseManager()
    with pytest.raises(RuntimeError, match="Database pool not initialized"):
        async with manager.get_conn():
            pass
