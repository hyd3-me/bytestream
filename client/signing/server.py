"""Signature page server: FastAPI app for browser-based wallet signing."""

# path: client/signing/server.py

# --- Imports ---

import asyncio
import html

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

# --- Public API ---


def create_app(nonce: str, message: str) -> tuple[FastAPI, asyncio.Future]:
    app = FastAPI()
    result_future: asyncio.Future = asyncio.get_event_loop().create_future()

    @app.get("/{path_nonce}", response_class=HTMLResponse)
    async def serve_page(path_nonce: str):
        if path_nonce != nonce:
            return HTMLResponse(status_code=404)
        return f"<!DOCTYPE html><html><body><pre>{html.escape(message)}</pre></body></html>"

    @app.post("/{path_nonce}/signature")
    async def submit_signature(path_nonce: str, request: Request):
        if path_nonce != nonce:
            return HTMLResponse(status_code=404)
        data = await request.json()
        if not result_future.done():
            result_future.set_result(data)
        return {"status": "ok"}

    return app, result_future
