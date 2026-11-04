"""Signature request orchestration: one-shot wrapper over SignatureSession."""

# path: client/signing/client.py

# --- Imports ---

from eth_account import Account
from eth_account.messages import encode_defunct

from client import utils
from client.signing import session as signing_session

# --- Public API ---


async def request_signature(
    message: str,
    description: str = "",
    timeout: int = signing_session.DEFAULT_SIGNATURE_TIMEOUT_SECONDS,
) -> dict:
    async with signing_session.SignatureSession() as session:
        result = await session.sign(message, description, timeout)
    recovered = Account.recover_message(
        encode_defunct(text=message), signature=result["signature"]
    )
    if utils.normalize_address(recovered) != utils.normalize_address(result["address"]):
        raise ValueError("signature does not match address")
    return result
