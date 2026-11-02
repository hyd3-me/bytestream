"""Unit tests for signing server."""

# path: client/tests/signing/test_server.py

# --- Imports ---

import pytest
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
