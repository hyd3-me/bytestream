"""Tests for uvicorn helpers."""

# path: shared/tests/test_uvicorn_helpers.py

# --- Imports ---

import asyncio

import pytest
import uvicorn
from fastapi import FastAPI

from shared import uvicorn_helpers

# --- Tests ---


@pytest.mark.asyncio
async def test_signaling_server_sets_event_on_startup():
    app = FastAPI()
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    signaling = uvicorn_helpers.SignalingServer(config)
    task = asyncio.create_task(signaling.serve())
    try:
        await asyncio.wait_for(signaling.wait_started(), timeout=5)
    finally:
        signaling.should_exit = True
        await task
