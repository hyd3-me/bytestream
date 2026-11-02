"""Signature request orchestration: run server, open browser, wait."""

# path: client/signing/client.py

# --- Imports ---

import asyncio
import secrets
import socket
import webbrowser

import uvicorn

from client.signing import server

# --- Constants ---

DEFAULT_SIGNATURE_TIMEOUT_SECONDS = 90

# --- Public API ---


async def request_signature(
    message: str,
    timeout: int = DEFAULT_SIGNATURE_TIMEOUT_SECONDS,
) -> dict:
    nonce = secrets.token_urlsafe(32)
    app, result_future = server.create_app(nonce, message)

    port = _find_free_port()
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    uvicorn_server = uvicorn.Server(config)
    server_task = asyncio.create_task(uvicorn_server.serve())

    try:
        while not uvicorn_server.started:
            await asyncio.sleep(0.01)

        url = f"http://127.0.0.1:{port}/{nonce}"
        if not webbrowser.open(url):
            print(f"Open in browser: {url}")

        return await asyncio.wait_for(result_future, timeout=timeout)
    finally:
        uvicorn_server.should_exit = True
        await server_task


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
