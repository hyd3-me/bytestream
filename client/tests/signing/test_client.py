"""Integration tests for signature request orchestration."""

# path: client/tests/signing/test_client.py

# --- Imports ---

import asyncio
from urllib.parse import urlparse

import httpx
import pytest
from eth_account.messages import encode_defunct

from client import crypto_constants
from client.signing import client, server

# --- Tests ---


@pytest.mark.asyncio
async def test_request_signature_returns_result(mocker, test_account):
    opened = asyncio.Event()
    opened_urls = []

    def fake_open(url):
        opened_urls.append(url)
        opened.set()
        return True

    mocker.patch("webbrowser.open", side_effect=fake_open)

    task = asyncio.create_task(
        client.request_signature(crypto_constants.FIXED_MESSAGE, timeout=5)
    )

    await asyncio.wait_for(opened.wait(), timeout=5)
    assert opened_urls

    parsed = urlparse(opened_urls[0])
    base = f"{parsed.scheme}://{parsed.netloc}"

    message = encode_defunct(text=crypto_constants.FIXED_MESSAGE)
    sig_hex = test_account.sign_message(message).signature.hex()
    payload = {
        "address": test_account.address.lower(),
        "signature": "0x" + sig_hex,
    }

    async with httpx.AsyncClient() as http:
        response = await http.post(
            f"{base}{parsed.path}",
            json=payload,
            headers={"Origin": base},
        )

    result = await asyncio.wait_for(task, timeout=5)
    assert response.status_code == 200
    assert result == payload


@pytest.mark.asyncio
async def test_request_signature_raises_timeout_and_stops_server(mocker):
    opened = asyncio.Event()
    opened_urls = []

    def fake_open(url):
        opened_urls.append(url)
        opened.set()
        return True

    mocker.patch("webbrowser.open", side_effect=fake_open)

    class _AutoTimeoutPending(dict):
        def __setitem__(self, key, value):
            future, message, description = value
            future.set_exception(asyncio.TimeoutError())
            super().__setitem__(key, value)

    original_create_app = server.create_app

    def fake_create_app(nonce):
        app = original_create_app(nonce)
        app.state.pending = _AutoTimeoutPending()
        return app

    mocker.patch.object(server, "create_app", side_effect=fake_create_app)

    task = asyncio.create_task(client.request_signature("test message", timeout=5))

    await asyncio.wait_for(opened.wait(), timeout=5)

    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(task, timeout=5)

    parsed = urlparse(opened_urls[0])
    base = f"{parsed.scheme}://{parsed.netloc}"
    payload = {"address": "0xabc", "signature": "0x123"}

    async with httpx.AsyncClient() as http:
        with pytest.raises(httpx.ConnectError):
            await http.post(
                f"{base}{parsed.path}",
                json=payload,
                headers={"Origin": base},
            )


@pytest.mark.asyncio
async def test_request_signature_rejects_invalid_signature(
    mocker, test_account, test_account_b
):
    opened = asyncio.Event()
    opened_urls = []

    def fake_open(url):
        opened_urls.append(url)
        opened.set()
        return True

    mocker.patch("webbrowser.open", side_effect=fake_open)

    task = asyncio.create_task(
        client.request_signature(crypto_constants.FIXED_MESSAGE, timeout=5)
    )

    await asyncio.wait_for(opened.wait(), timeout=5)

    parsed = urlparse(opened_urls[0])
    base = f"{parsed.scheme}://{parsed.netloc}"

    message = encode_defunct(text=crypto_constants.FIXED_MESSAGE)
    sig_hex = test_account_b.sign_message(message).signature.hex()
    payload = {
        "address": test_account.address.lower(),
        "signature": "0x" + sig_hex,
    }

    async with httpx.AsyncClient() as http:
        await http.post(
            f"{base}{parsed.path}",
            json=payload,
            headers={"Origin": base},
        )

    with pytest.raises(ValueError):
        await asyncio.wait_for(task, timeout=5)
