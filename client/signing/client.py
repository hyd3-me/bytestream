"""Signature request orchestration: run server, open browser, wait."""

# path: client/signing/client.py

# --- Imports ---

import asyncio
import secrets
import webbrowser

import uvicorn
from eth_account import Account
from eth_account.messages import encode_defunct

from client import utils
from client.signing import server

# --- Constants ---

DEFAULT_SIGNATURE_TIMEOUT_SECONDS = 90

# --- Public API ---


async def request_signature(
    message: str,
    timeout: int = DEFAULT_SIGNATURE_TIMEOUT_SECONDS,
) -> dict:
    nonce = secrets.token_urlsafe(32)
    app = server.create_app(nonce)

    req_id = secrets.token_urlsafe(16)
    future = asyncio.get_running_loop().create_future()
    app.state.pending[req_id] = (future, message, "")

    started = asyncio.Event()
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=0,
        log_level="warning",
        access_log=False,
    )
    uvicorn_server = server.SignalingServer(config, started)
    server_task = asyncio.create_task(uvicorn_server.serve())

    try:
        await started.wait()

        port = uvicorn_server.servers[0].sockets[0].getsockname()[1]
        url = f"http://127.0.0.1:{port}/{nonce}/sign/{req_id}"
        if not webbrowser.open(url):
            print(f"Open in browser: {url}")

        result = await asyncio.wait_for(future, timeout=timeout)
        recovered = Account.recover_message(
            encode_defunct(text=message), signature=result["signature"]
        )
        if utils.normalize_address(recovered) != utils.normalize_address(
            result["address"]
        ):
            raise ValueError("signature does not match address")
        return result
    finally:
        app.state.pending.pop(req_id, None)
        uvicorn_server.should_exit = True
        await server_task
