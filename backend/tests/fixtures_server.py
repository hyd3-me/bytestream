"""Server-related test fixtures."""

# path: backend/tests/fixtures_server.py

# --- Imports ---

import asyncio
import socket

import pytest_asyncio
import uvicorn
from main import app
import shared.uvicorn_helpers as uvicorn_helpers

# --- Helpers ---


def reset_redis_pool():
    from app.core.redis import get_redis_pool

    get_redis_pool.cache_clear()


async def reset_db_pool():
    from app.core.database import db_manager

    if db_manager._pool is not None:
        await db_manager.close()


async def reset_infrastructure():
    reset_redis_pool()
    await reset_db_pool()


# --- Fixtures ---


@pytest_asyncio.fixture
async def live_server():
    await reset_infrastructure()

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn_helpers.SignalingServer(config)
    task = asyncio.create_task(server.serve())
    await server.wait_started()

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    await task
