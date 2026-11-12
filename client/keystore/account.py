"""Account orchestration: setup, unlock, and tab restore."""

# path: client/keystore/account.py

# --- Imports ---

import secrets

import client.crypto as crypto
import client.crypto_constants as crypto_constants
import client.utils as utils
from client.storage.base import Storage
from client.keystore import at_rest
from client.protocol import package_ops
from client.keystore.browser import packages as browser_packages
from client.keystore.browser import device, protection, recovery
from client.keystore.memory import session
from client.keystore.tab import tab_keys, tab_state
from client.signing import provider as signing_provider

# --- Public API ---


async def restore_tab_session(storage: Storage) -> dict:
    address = tab_state.get_active_address()
    if address is None:
        return {"status": "no_active_session"}
    tab_secret = await tab_keys.get_tab_secret(storage)
    if tab_secret is None:
        return {"status": "no_tab_secret"}
    master_key_id = await tab_state.get_current_master_key_id(storage, address)
    if master_key_id is None:
        return {"status": "no_current_key"}
    blob = await tab_keys.load_master_key_for_tab(storage, master_key_id)
    if blob is None:
        return {"status": "no_master_key"}
    ciphertext, nonce = blob
    master_key = at_rest.decrypt_master_key(ciphertext, nonce, tab_secret)
    session.unlock_session(address, master_key_id, master_key)
    return {"status": "ok", "master_key_id": master_key_id}


async def unlock_account(
    storage: Storage, eth_address: str, pin: str | None = None
) -> dict:
    protection_record = await protection.get_protection_type(storage, eth_address)
    if protection_record["type"] == "none":
        return {"status": "no_master_key"}
    if protection_record["type"] == "device_key":
        recovery_key = await device.get_or_create_device_key()
    elif protection_record["type"] == "pin":
        if await protection.is_locked(storage, eth_address):
            return {"status": "locked"}
        if pin is None:
            return {"status": "pin_required"}
        if not await protection.verify_pin(storage, eth_address, pin):
            return {"status": "wrong_pin"}
        recovery_key = await protection.derive_pin_key(storage, eth_address, pin)
    else:
        return {"status": "unknown_protection_type"}
    master_key_id = await tab_state.get_current_master_key_id(storage, eth_address)
    if master_key_id is None:
        return {"status": "no_current_key"}
    blob = await recovery.load_master_key_for_recovery(storage, master_key_id)
    if blob is None:
        return {"status": "no_master_key"}
    ciphertext, nonce = blob
    master_key = at_rest.decrypt_master_key(ciphertext, nonce, recovery_key)
    session.unlock_session(eth_address, master_key_id, master_key)
    tab_state.set_active_address(eth_address)
    return {"status": "ok", "master_key_id": master_key_id}


async def setup_new_account(
    storage: Storage, provider: signing_provider.SignatureProvider
) -> dict:
    address, master_key_signature = await provider.sign(
        crypto_constants.FIXED_MESSAGE,
        crypto_constants.MASTER_KEY_SIGNATURE_DESCRIPTION,
    )
    eth_address = utils.normalize_address(address)

    master_key = crypto.derive_master_key(master_key_signature)
    _, x25519_public = crypto.derive_x25519_keypair(master_key)
    _, ed25519_public = crypto.derive_ed25519_keypair(master_key)

    base_package = package_ops.build_key_package(
        eth_address, x25519_public, ed25519_public
    )
    canonical = package_ops.build_canonical(base_package)
    package_signer_address, package_signature = await provider.sign(
        canonical,
        crypto_constants.PACKAGE_SIGNATURE_DESCRIPTION,
    )
    if utils.normalize_address(package_signer_address) != eth_address:
        raise ValueError(
            f"second signature is from {package_signer_address}, "
            f"expected {eth_address}"
        )
    signed_package = package_ops.attach_signature(base_package, package_signature)
    master_key_id = signed_package["master_key_id"]

    device_key = await device.get_or_create_device_key()
    tab_secret = secrets.token_bytes(32)
    recovery_ciphertext, recovery_nonce = at_rest.encrypt_master_key(
        master_key, device_key
    )
    tab_ciphertext, tab_nonce = at_rest.encrypt_master_key(master_key, tab_secret)

    await browser_packages.store_key_package(storage, signed_package)
    await tab_state.set_current_master_key_id(storage, eth_address, master_key_id)
    await protection.set_device_key_protection(storage, eth_address)
    await recovery.store_master_key_for_recovery(
        storage, master_key_id, recovery_ciphertext, recovery_nonce
    )
    await tab_keys.set_tab_secret(storage, tab_secret)
    await tab_keys.store_master_key_for_tab(
        storage, master_key_id, tab_ciphertext, tab_nonce
    )

    session.unlock_session(eth_address, master_key_id, master_key)
    tab_state.set_active_address(eth_address)

    return {"status": "ok", "master_key_id": master_key_id}
