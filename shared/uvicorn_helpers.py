"""Uvicorn helpers: server with started event."""

# path: shared/uvicorn_helpers.py

# --- Imports ---

import asyncio

import uvicorn

# --- Public API ---


class SignalingServer(uvicorn.Server):
    def __init__(self, config: uvicorn.Config):
        super().__init__(config)
        self._started_event = asyncio.Event()

    async def startup(self, sockets=None):
        await super().startup(sockets)
        self._started_event.set()

    async def wait_started(self) -> None:
        """Wait until the server has bound its socket and is accepting connections."""
        await self._started_event.wait()
