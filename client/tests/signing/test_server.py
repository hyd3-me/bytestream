"""Unit tests for signing server."""

# path: client/tests/signing/test_server.py

# --- Imports ---

import asyncio

import pytest
import uvicorn
from httpx import AsyncClient, ASGITransport

from client import crypto_constants
from client.signing import server

# --- Tests ---


@pytest.mark.asyncio
async def test_serve_page_returns_html_for_valid_nonce():
    app, _ = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.get("/test-nonce")

    assert response.status_code == 200
    assert crypto_constants.FIXED_MESSAGE in response.text


@pytest.mark.asyncio
async def test_serve_page_returns_404_for_wrong_nonce():
    app, _ = server.create_app("correct-nonce", crypto_constants.FIXED_MESSAGE)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.get("/wrong-nonce")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_submit_signature_resolves_future():
    app, future = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    payload = {"address": "0xabc", "signature": "0x123"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.post(
            "/test-nonce/signature",
            json=payload,
            headers={"Origin": "http://127.0.0.1:9999"},
        )

    assert response.status_code == 200
    assert future.done()
    assert future.result() == payload


@pytest.mark.asyncio
async def test_submit_signature_rejects_second_post():
    app, future = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    first_payload = {"address": "0xabc", "signature": "0x123"}
    second_payload = {"address": "0xdef", "signature": "0x456"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        first_response = await client.post(
            "/test-nonce/signature",
            json=first_payload,
            headers={"Origin": "http://127.0.0.1:9999"},
        )
        second_response = await client.post(
            "/test-nonce/signature",
            json=second_payload,
            headers={"Origin": "http://127.0.0.1:9999"},
        )

    assert first_response.status_code == 200
    assert second_response.status_code == 404
    assert future.result() == first_payload


@pytest.mark.asyncio
async def test_submit_signature_rejects_wrong_origin():
    app, future = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    payload = {"address": "0xabc", "signature": "0x123"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.post(
            "/test-nonce/signature",
            json=payload,
            headers={"Origin": "http://evil.com"},
        )

    assert response.status_code == 403
    assert not future.done()


@pytest.mark.asyncio
async def test_submit_signature_rejects_wrong_host():
    app, future = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    payload = {"address": "0xabc", "signature": "0x123"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.post(
            "/test-nonce/signature",
            json=payload,
            headers={"Host": "evil.com", "Origin": "http://127.0.0.1:9999"},
        )

    assert response.status_code == 403
    assert not future.done()


@pytest.mark.asyncio
async def test_submit_signature_rejects_non_json_content_type():
    app, future = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    payload = '{"address": "0xabc", "signature": "0x123"}'
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.post(
            "/test-nonce/signature",
            content=payload,
            headers={
                "Content-Type": "text/plain",
                "Origin": "http://127.0.0.1:9999",
            },
        )

    assert response.status_code == 415
    assert not future.done()


@pytest.mark.asyncio
async def test_submit_signature_rejects_missing_fields():
    app, future = server.create_app("test-nonce", crypto_constants.FIXED_MESSAGE)
    payload = {"address": "0xabc"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://127.0.0.1:9999"
    ) as client:
        response = await client.post(
            "/test-nonce/signature",
            json=payload,
            headers={"Origin": "http://127.0.0.1:9999"},
        )

    assert response.status_code == 422
    assert not future.done()


@pytest.mark.asyncio
async def test_signaling_server_sets_event_on_startup():
    started = asyncio.Event()
    app, _ = server.create_app("nonce", "msg")
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    signaling = server.SignalingServer(config, started)
    task = asyncio.create_task(signaling.serve())
    try:
        await asyncio.wait_for(started.wait(), timeout=5)
        assert started.is_set()
    finally:
        signaling.should_exit = True
        await task
