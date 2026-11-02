"""Signature page server: FastAPI app for browser-based wallet signing."""

# path: client/signing/server.py

# --- Imports ---

import asyncio
import html

from fastapi import FastAPI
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

    return app, result_future
