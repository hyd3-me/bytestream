"""Unit tests for SignatureProvider implementations."""

# path: client/tests/signing/test_provider.py

# --- Imports ---

import pytest
from eth_account import Account
from eth_account.messages import encode_defunct

from client.signing import provider as provider_module

# --- Tests ---


@pytest.mark.asyncio
async def test_local_signer_provider_signs_message(test_account):
    provider = provider_module.LocalSignerProvider(test_account)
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
    async with provider_module.LocalSignerProvider(test_account) as p:
        assert isinstance(p, provider_module.SignatureProvider)
        address, signature = await p.sign("test message")
        assert address == test_account.address.lower()
        assert isinstance(signature, bytes)
