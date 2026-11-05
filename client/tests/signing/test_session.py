"""Integration tests for SignatureSession."""

# path: client/tests/signing/test_session.py

# --- Imports ---

import asyncio
from urllib.parse import urlparse

import httpx
import pytest

from client.signing import session as signing_session

# --- Tests ---


@pytest.mark.asyncio
async def test_session_handles_two_sign_requests(mocker):
    url_queue: asyncio.Queue[str] = asyncio.Queue()

    def fake_open(url):
        url_queue.put_nowait(url)
        return True

    mocker.patch("webbrowser.open", side_effect=fake_open)

    async def run():
        async with signing_session.SignatureSession() as s:
            r1 = await s.sign("message one", "description one")
            r2 = await s.sign("message two", "description two")
        return r1, r2

    task = asyncio.create_task(run())

    payload1 = {"address": "0xaaa", "signature": "0x111"}
    url1 = await asyncio.wait_for(url_queue.get(), timeout=5)
    parsed1 = urlparse(url1)
    base = f"{parsed1.scheme}://{parsed1.netloc}"
    async with httpx.AsyncClient() as http:
        resp1 = await http.post(
            f"{base}{parsed1.path}",
            json=payload1,
            headers={"Origin": base},
        )
    assert resp1.status_code == 200

    payload2 = {"address": "0xbbb", "signature": "0x222"}
    url2 = await asyncio.wait_for(url_queue.get(), timeout=5)
    parsed2 = urlparse(url2)
    async with httpx.AsyncClient() as http:
        resp2 = await http.post(
            f"{base}{parsed2.path}",
            json=payload2,
            headers={"Origin": base},
        )
    assert resp2.status_code == 200

    r1, r2 = await asyncio.wait_for(task, timeout=5)
    assert r1 == payload1
    assert r2 == payload2
    assert parsed1.path != parsed2.path
