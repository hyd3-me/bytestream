"""SignatureProvider: abstract interface for message signing."""

# path: client/signing/provider.py

# --- Imports ---

from abc import ABC, abstractmethod

from eth_account.messages import encode_defunct

from client.signing import session as signing_session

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


class BrowserSignatureProvider(SignatureProvider):
    def __init__(self):
        self._session: signing_session.SignatureSession | None = None

    async def __aenter__(self) -> "BrowserSignatureProvider":
        self._session = await signing_session.SignatureSession().__aenter__()
        return self

    async def __aexit__(self, *exc) -> None:
        if self._session is not None:
            await self._session.__aexit__(*exc)
            self._session = None

    async def sign(self, message: str, description: str = "") -> tuple[str, bytes]:
        if self._session is None:
            raise RuntimeError(
                "BrowserSignatureProvider must be used as context manager"
            )
        result = await self._session.sign(message, description)
        return (
            result["address"].lower(),
            bytes.fromhex(result["signature"].removeprefix("0x")),
        )
