"""Signature page server: FastAPI app for browser-based wallet signing."""

# path: client/signing/server.py

# --- Imports ---

import asyncio
import html
from urllib.parse import urlparse

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ValidationError

# --- Constants ---

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})

PendingEntry = tuple[asyncio.Future, str, str]


class SignaturePayload(BaseModel):
    address: str
    signature: str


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


# --- Public API ---


def create_app(nonce: str) -> FastAPI:
    app = FastAPI()
    app.state.pending: dict[str, PendingEntry] = {}

    @app.get("/{path_nonce}/sign/{req_id}", response_class=HTMLResponse)
    async def serve_page(path_nonce: str, req_id: str):
        if path_nonce != nonce or req_id not in app.state.pending:
            return HTMLResponse(status_code=404)
        _, message, description = app.state.pending[req_id]
        return (
            f"<!DOCTYPE html><html><body>"
            f"<h1>{html.escape(description)}</h1>"
            f"<pre>{html.escape(message)}</pre>"
            f"</body></html>"
        )

    @app.post("/{path_nonce}/sign/{req_id}")
    async def submit_signature(path_nonce: str, req_id: str, request: Request):
        if path_nonce != nonce or req_id not in app.state.pending:
            return HTMLResponse(status_code=404)
        future, _, _ = app.state.pending[req_id]
        if future.done():
            return HTMLResponse(status_code=404)
        host = request.headers.get("host", "")
        if urlparse("//" + host).hostname not in _LOOPBACK_HOSTS:
            return HTMLResponse(status_code=403)
        origin = request.headers.get("origin")
        if origin is not None and urlparse(origin).hostname not in _LOOPBACK_HOSTS:
            return HTMLResponse(status_code=403)
        content_type = request.headers.get("content-type", "")
        if not content_type.startswith("application/json"):
            return HTMLResponse(status_code=415)
        raw = await request.json()
        try:
            payload = SignaturePayload(**raw)
        except ValidationError:
            return HTMLResponse(status_code=422)
        future.set_result(payload.model_dump())
        del app.state.pending[req_id]
        return {"status": "ok"}

    return app
