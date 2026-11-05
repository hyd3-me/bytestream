"""SignatureProvider: abstract interface for message signing."""

# path: client/signing/provider.py

# --- Imports ---

from abc import ABC, abstractmethod

from eth_account.messages import encode_defunct

# --- Public API ---


class SignatureProvider(ABC):
    @abstractmethod
    async def sign(self, message: str, description: str = "") -> tuple[str, bytes]:
        """Sign message; return (lowercase_address, signature_bytes).

        Implementations MUST return the address in lowercase. Callers rely on
        this contract and do not re-normalize.
        """

    async def __aenter__(self) -> "SignatureProvider":
        return self

    async def __aexit__(self, *exc) -> None:
        pass


class LocalSignerProvider(SignatureProvider):
    def __init__(self, account):
        self._account = account

    async def sign(self, message: str, description: str = "") -> tuple[str, bytes]:
        encoded = encode_defunct(text=message)
        signature = self._account.sign_message(encoded).signature
        return self._account.address.lower(), signature
