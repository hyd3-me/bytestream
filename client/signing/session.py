"""Signature session: one local server for a sequence of sign requests."""

# path: client/signing/session.py

# --- Imports ---

import asyncio
import secrets
import webbrowser

import uvicorn
from fastapi import FastAPI

from client.signing import server
import shared.uvicorn_helpers as uvicorn_helpers

# --- Constants ---

DEFAULT_SIGNATURE_TIMEOUT_SECONDS = 180

# --- Public API ---


class SignatureSession:
    def __init__(self):
        self._nonce = ""
        self._app: FastAPI | None = None
        self._uvicorn: uvicorn_helpers.SignalingServer | None = None
        self._uvicorn_task: asyncio.Task | None = None
        self._port = 0

    async def __aenter__(self) -> "SignatureSession":
        self._nonce = secrets.token_urlsafe(32)
        self._app = server.create_app(self._nonce)

        config = uvicorn.Config(
            self._app,
            host="127.0.0.1",
            port=0,
            log_level="warning",
            access_log=False,
        )
        self._uvicorn = uvicorn_helpers.SignalingServer(config)
        self._uvicorn_task = asyncio.create_task(self._uvicorn.serve())

        await self._uvicorn.wait_started()
        self._port = self._uvicorn.servers[0].sockets[0].getsockname()[1]
        return self

    async def sign(
        self,
        message: str,
        description: str = "",
        timeout: int = DEFAULT_SIGNATURE_TIMEOUT_SECONDS,
    ) -> dict:
        if self._app is None:
            raise RuntimeError("SignatureSession must be used as context manager")

        req_id = secrets.token_urlsafe(16)
        future = asyncio.get_running_loop().create_future()
        self._app.state.pending[req_id] = (future, message, description)

        try:
            url = f"http://127.0.0.1:{self._port}/{self._nonce}/sign/{req_id}"
            if not webbrowser.open(url):
                print(f"Open in browser: {url}")
            return await asyncio.wait_for(future, timeout=timeout)
        finally:
            self._app.state.pending.pop(req_id, None)

    async def __aexit__(self, *exc) -> None:
        if self._uvicorn is None or self._uvicorn_task is None:
            return
        self._uvicorn.should_exit = True
        await self._uvicorn_task
