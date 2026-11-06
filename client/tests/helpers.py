"""Test helpers: LocalSignerProvider and package signing."""

# path: client/tests/helpers.py

# --- Imports ---

from eth_account.messages import encode_defunct

from client.protocol import package_ops
from client.signing import provider as signing_provider

# --- Public API ---


class LocalSignerProvider(signing_provider.SignatureProvider):
    def __init__(self, account):
        self._account = account

    async def sign(self, message: str, description: str = "") -> tuple[str, bytes]:
        encoded = encode_defunct(text=message)
        signature = self._account.sign_message(encoded).signature
        return self._account.address.lower(), signature


async def sign_package(account, base_package: dict) -> dict:
    async with LocalSignerProvider(account) as provider:
        _, signature = await provider.sign(package_ops.build_canonical(base_package))
    return package_ops.attach_signature(base_package, signature)
