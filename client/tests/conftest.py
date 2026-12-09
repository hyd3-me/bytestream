"""Shared pytest fixtures for client tests."""

# path: client/tests/conftest.py

# --- Imports ---

import logging
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent  # source directory
backend_dir = project_root / "backend"

sys.path.insert(0, str(project_root))
sys.path.insert(0, str(backend_dir))

from dotenv import dotenv_values
from web3 import Web3
from eth_account.messages import encode_defunct
import pytest
import pytest_asyncio

from client import crypto, crypto_constants, utils
from client.signing import provider as signing_provider
from client.storage import dict_storage
from client.tests import helpers
from backend.tests.fixtures_server import live_server  # noqa: F401
from client.keystore.browser import device as keystore_device
from client.keystore.browser import packages as keystore_browser_packages
from client.keystore.browser import protection as keystore_account_protection
from client.keystore.browser import recovery as keystore_recovery
from client.keystore.browser import secrets as keystore_secrets
from client.keystore.memory import session as keystore_session
from client.keystore.tab import tab_keys as keystore_tab_keys
from client.keystore.tab import tab_state as keystore_tab_state
from client import session
from client import repl
from client.keystore import account
from client.network import client as network_client
from client.network import config as network_config
from client.protocol import exchange
from client.protocol import package_ops

env_path = project_root / ".env"


# --- Fixtures ---


@pytest.fixture(scope="session")
def test_account():
    env_vars = dotenv_values(env_path)
    private_key = env_vars.get("TEST_ACCOUNT_PRIVATE_KEY")
    if not private_key:
        pytest.fail("TEST_ACCOUNT_PRIVATE_KEY not set in .env")
    w3 = Web3()
    return w3.eth.account.from_key(private_key)


@pytest.fixture(scope="session")
def test_account_b():
    env_vars = dotenv_values(env_path)
    private_key = env_vars.get("TEST_ACCOUNT_PRIVATE_KEY_2")
    if not private_key:
        pytest.fail("TEST_ACCOUNT_PRIVATE_KEY_2 not set in .env")
    w3 = Web3()
    return w3.eth.account.from_key(private_key)


@pytest.fixture(scope="session")
def master_key_a(test_account):
    message = encode_defunct(text=crypto_constants.FIXED_MESSAGE)
    signature = test_account.sign_message(message).signature
    return bytes(crypto.derive_master_key(signature))


@pytest.fixture(scope="session")
def master_key_b(test_account_b):
    message = encode_defunct(text=crypto_constants.FIXED_MESSAGE)
    signature = test_account_b.sign_message(message).signature
    return bytes(crypto.derive_master_key(signature))


@pytest.fixture(scope="session")
def x25519_keypair_a(master_key_a):
    return crypto.derive_x25519_keypair(master_key_a)


@pytest.fixture(scope="session")
def x25519_keypair_b(master_key_b):
    return crypto.derive_x25519_keypair(master_key_b)


@pytest.fixture(scope="session")
def ed25519_keypair_a(master_key_a):
    return crypto.derive_ed25519_keypair(master_key_a)


@pytest.fixture(scope="session")
def ed25519_keypair_b(master_key_b):
    return crypto.derive_ed25519_keypair(master_key_b)


@pytest.fixture
def master_key():
    return b"\x01" * 32


@pytest.fixture
def x25519_keypair(master_key):
    return crypto.derive_x25519_keypair(master_key)


@pytest.fixture
def ed25519_keypair(master_key):
    return crypto.derive_ed25519_keypair(master_key)


@pytest_asyncio.fixture
async def signed_package(test_account, x25519_keypair_a, ed25519_keypair_a):
    _, x_pub = x25519_keypair_a
    _, e_pub = ed25519_keypair_a
    address = utils.normalize_address(test_account.address)
    base = package_ops.build_key_package(address, x_pub, e_pub)
    return await helpers.sign_package(test_account, base)


@pytest.fixture(autouse=True)
def _clear_crypto_state():
    keystore_secrets._secrets.clear()
    keystore_tab_state._active_address = None
    keystore_session._sessions.clear()
    yield
    keystore_secrets._secrets.clear()
    keystore_tab_state._active_address = None


@pytest_asyncio.fixture
async def signed_package_b(test_account_b, x25519_keypair_b, ed25519_keypair_b):
    _, x_pub = x25519_keypair_b
    _, e_pub = ed25519_keypair_b
    address = utils.normalize_address(test_account_b.address)
    base = package_ops.build_key_package(address, x_pub, e_pub)
    return await helpers.sign_package(test_account_b, base)


@pytest.fixture
def mock_device_key(mocker):
    key = b"\x01" * 32
    mocker.patch(
        "client.keystore.browser.device.get_or_create_device_key",
        return_value=key,
    )
    return key


@pytest_asyncio.fixture
async def messaging_ready(test_account, test_account_b, mocker):
    mocker.patch(
        "client.keystore.browser.device.get_or_create_device_key",
        return_value=b"\x01" * 32,
    )
    alice = utils.normalize_address(test_account.address)
    bob = utils.normalize_address(test_account_b.address)

    async with dict_storage.DictStorage() as storage:
        async with helpers.LocalSignerProvider(test_account) as provider_a:
            result_a = await account.setup_new_account(storage, provider_a)
        async with helpers.LocalSignerProvider(test_account_b) as provider_b:
            result_b = await account.setup_new_account(storage, provider_b)

        room_id = utils.get_dm_room_id(alice, bob)
        request = await exchange.build_key_exchange_request(
            storage, alice, bob, room_id
        )
        response = await exchange.handle_key_exchange_request(storage, request, bob)
        await exchange.handle_key_exchange_response(storage, response, alice)

        await keystore_secrets.derive_and_store_secret(storage, alice, bob)
        await keystore_secrets.derive_and_store_secret(storage, bob, alice)

        yield {
            "alice": alice,
            "bob": bob,
            "alice_mkid": result_a["master_key_id"],
            "bob_mkid": result_b["master_key_id"],
            "room_id": room_id,
            "storage": storage,
        }


@pytest_asyncio.fixture
async def storage():
    async with dict_storage.DictStorage() as s:
        yield s


@pytest.fixture
def mock_network_client(mocker):
    mock_network = mocker.MagicMock()
    mock_network.connect = mocker.AsyncMock()
    mock_network.emit = mocker.AsyncMock()
    mock_network.wait_connected = mocker.AsyncMock()
    mock_network.on = mocker.MagicMock()
    return mock_network


@pytest.fixture
def client_session(storage, mock_network_client):
    return session.ClientSession(storage, mock_network_client)


@pytest_asyncio.fixture
async def storage_with_account(storage, test_account, mock_device_key):
    async with helpers.LocalSignerProvider(test_account) as provider:
        await account.setup_new_account(storage, provider)
    yield storage


@pytest_asyncio.fixture
async def integration_client_session(live_server, storage_with_account):
    async with network_client.NetworkClient(
        network_config.ServerConfig(url=live_server)
    ) as transport:
        yield session.ClientSession(storage_with_account, transport)


@pytest.fixture
def mock_sio(mocker):
    mock_sio = mocker.MagicMock()
    mock_sio.connect = mocker.AsyncMock()
    mock_sio.disconnect = mocker.AsyncMock()
    mocker.patch("socketio.AsyncClient", return_value=mock_sio)
    return mock_sio


@pytest.fixture
def mock_prompt(mocker):
    prompt = mocker.AsyncMock()
    mocker.patch.object(
        repl,
        "PromptSession",
        return_value=mocker.MagicMock(prompt_async=prompt),
    )
    return prompt


@pytest.fixture
def client_repl(client_session, mock_prompt):
    return repl.Repl(client_session)


@pytest.fixture
def mock_open_session(mocker):
    mock_open = mocker.patch.object(session, "open_session")
    mock_open.return_value.__aenter__ = mocker.AsyncMock(
        return_value=mocker.MagicMock()
    )
    mock_open.return_value.__aexit__ = mocker.AsyncMock(return_value=False)
    return mock_open


@pytest.fixture
def mock_repl(mocker):
    mock_cls = mocker.patch.object(repl, "Repl")
    mock_cls.return_value.run = mocker.AsyncMock()
    return mock_cls


@pytest.fixture
def log_record():
    def _make(**kwargs):
        defaults = {
            "name": "client.session",
            "level": logging.INFO,
            "pathname": __file__,
            "lineno": 1,
            "msg": "test message",
            "args": (),
            "exc_info": None,
        }
        defaults.update(kwargs)
        return logging.LogRecord(**defaults)

    return _make
