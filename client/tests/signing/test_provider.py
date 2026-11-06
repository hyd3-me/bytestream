"""Unit tests for SignatureProvider implementations."""

# path: client/tests/signing/test_provider.py

# --- Imports ---

import asyncio
from urllib.parse import urlparse

import httpx
import pytest
from eth_account import Account
from eth_account.messages import encode_defunct

from client.signing import provider as provider_module
from client.tests import helpers

# --- Tests ---


@pytest.mark.asyncio
async def test_local_signer_provider_signs_message(test_account):
    provider = helpers.LocalSignerProvider(test_account)
    message = "test message"

    address, signature = await provider.sign(message, "test description")

    assert isinstance(provider, provider_module.SignatureProvider)
    assert address == test_account.address.lower()
    recovered = Account.recover_message(
        encode_defunct(text=message), signature=signature
    )
    assert recovered.lower() == address


@pytest.mark.asyncio
async def test_local_signer_provider_works_as_context_manager(test_account):
    async with helpers.LocalSignerProvider(test_account) as p:
        assert isinstance(p, provider_module.SignatureProvider)
        address, signature = await p.sign("test message")
        assert address == test_account.address.lower()
        assert isinstance(signature, bytes)


@pytest.mark.asyncio
async def test_browser_signer_provider_signs_via_real_session(mocker):
    url_queue: asyncio.Queue[str] = asyncio.Queue()

    def fake_open(url):
        url_queue.put_nowait(url)
        return True

    mocker.patch("webbrowser.open", side_effect=fake_open)

    async with provider_module.BrowserSignatureProvider() as p:
        assert isinstance(p, provider_module.SignatureProvider)
        task = asyncio.create_task(p.sign("msg", "desc"))
        url = await asyncio.wait_for(url_queue.get(), timeout=5)
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        async with httpx.AsyncClient() as http:
            response = await http.post(
                f"{base}{parsed.path}",
                json={"address": "0xAbCdEf", "signature": "0x1234"},
                headers={"Origin": base},
            )
        assert response.status_code == 200
        address, signature = await asyncio.wait_for(task, timeout=5)

    assert address == "0xabcdef"
    assert signature == b"\x12\x34"
