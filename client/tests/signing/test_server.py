"""Unit tests for signing server."""

# path: client/tests/signing/test_server.py

# --- Imports ---

import asyncio

import pytest
import pytest_asyncio
import uvicorn
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport

from client import crypto_constants
from client.signing import server


class SignatureClient(AsyncClient):
    app: FastAPI

    def __init__(self, app: FastAPI, **kwargs):
        super().__init__(**kwargs)
        self.app = app

    async def __aenter__(self) -> "SignatureClient":
        await super().__aenter__()
        return self


# --- Fixtures ---


@pytest_asyncio.fixture
async def signature_client():
    app = server.create_app("test-nonce")
    async with SignatureClient(
        app=app,
        transport=ASGITransport(app=app),
        base_url="http://127.0.0.1:9999",
    ) as client:
        yield client


@pytest_asyncio.fixture
async def register_request(signature_client):
    def _register(
        message=crypto_constants.FIXED_MESSAGE,
        description="Test description",
        req_id="req1",
    ):
        future = asyncio.Future()
        signature_client.app.state.pending[req_id] = (future, message, description)
        return req_id, future

    return _register


# --- Tests ---


@pytest.mark.asyncio
async def test_serve_page_returns_html_for_valid_nonce(
    signature_client, register_request
):
    req_id, future = register_request()
    response = await signature_client.get(f"/test-nonce/sign/{req_id}")

    assert response.status_code == 200
    assert crypto_constants.FIXED_MESSAGE in response.text
    assert not future.done()


@pytest.mark.asyncio
async def test_serve_page_returns_404_for_wrong_nonce(signature_client):
    response = await signature_client.get("/wrong-nonce/sign/req1")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_submit_signature_resolves_future(signature_client, register_request):
    req_id, future = register_request()
    payload = {"address": "0xabc", "signature": "0x123"}
    response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        json=payload,
        headers={"Origin": "http://127.0.0.1:9999"},
    )

    assert response.status_code == 200
    assert future.done()
    assert future.result() == payload


@pytest.mark.asyncio
async def test_submit_signature_rejects_second_post(signature_client, register_request):
    req_id, future = register_request()
    first_payload = {"address": "0xabc", "signature": "0x123"}
    second_payload = {"address": "0xdef", "signature": "0x456"}
    first_response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        json=first_payload,
        headers={"Origin": "http://127.0.0.1:9999"},
    )
    second_response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        json=second_payload,
        headers={"Origin": "http://127.0.0.1:9999"},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 404
    assert future.result() == first_payload


@pytest.mark.asyncio
async def test_submit_signature_rejects_wrong_origin(
    signature_client, register_request
):
    req_id, future = register_request()
    payload = {"address": "0xabc", "signature": "0x123"}
    response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        json=payload,
        headers={"Origin": "http://evil.com"},
    )

    assert response.status_code == 403
    assert not future.done()


@pytest.mark.asyncio
async def test_submit_signature_rejects_wrong_host(signature_client, register_request):
    req_id, future = register_request()
    payload = {"address": "0xabc", "signature": "0x123"}
    response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        json=payload,
        headers={"Host": "evil.com", "Origin": "http://127.0.0.1:9999"},
    )

    assert response.status_code == 403
    assert not future.done()


@pytest.mark.asyncio
async def test_submit_signature_rejects_non_json_content_type(
    signature_client, register_request
):
    req_id, future = register_request()
    payload = '{"address": "0xabc", "signature": "0x123"}'
    response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        content=payload,
        headers={
            "Content-Type": "text/plain",
            "Origin": "http://127.0.0.1:9999",
        },
    )

    assert response.status_code == 415
    assert not future.done()


@pytest.mark.asyncio
async def test_submit_signature_rejects_missing_fields(
    signature_client, register_request
):
    req_id, future = register_request()
    payload = {"address": "0xabc"}
    response = await signature_client.post(
        f"/test-nonce/sign/{req_id}",
        json=payload,
        headers={"Origin": "http://127.0.0.1:9999"},
    )

    assert response.status_code == 422
    assert not future.done()


@pytest.mark.asyncio
async def test_signaling_server_sets_event_on_startup():
    app = server.create_app("nonce")
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    signaling = server.SignalingServer(config)
    task = asyncio.create_task(signaling.serve())
    try:
        await asyncio.wait_for(signaling.wait_started(), timeout=5)
    finally:
        signaling.should_exit = True
        await task


@pytest.mark.asyncio
async def test_serve_page_includes_description(signature_client, register_request):
    req_id, _ = register_request(message="Test message", description="Test description")
    response = await signature_client.get(f"/test-nonce/sign/{req_id}")

    assert response.status_code == 200
    assert "Test description" in response.text
    assert "Test message" in response.text
