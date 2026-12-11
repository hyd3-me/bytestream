"""Tests for client CLI."""

# path: client/tests/test_cli.py

# --- Imports ---

import pytest

from client import cli
from client.network import config as network_config

# --- Tests ---


@pytest.mark.asyncio
async def test_main_runs_repl(mocker, mock_open_session, mock_repl):
    mock_args = mocker.Mock()
    mock_args.server_url = None
    mock_args.debug = False
    mocker.patch("client.cli.parse_args", return_value=mock_args)

    await cli.main()

    mock_repl.return_value.run.assert_awaited_once()


def test_parse_args_defaults():
    args = cli.parse_args([])
    assert args.server_url is None
    assert args.debug is False


def test_parse_args_custom_server():
    args = cli.parse_args(["--server", "https://custom.app"])
    assert args.server_url == "https://custom.app"


def test_parse_args_debug_flag():
    args = cli.parse_args(["--debug"])
    assert args.debug is True


@pytest.mark.asyncio
async def test_main_calls_parse_args(mocker, mock_open_session, mock_repl):
    mock_args = mocker.Mock()
    mock_args.server_url = None
    mock_args.debug = False
    mock_parse_args = mocker.patch("client.cli.parse_args", return_value=mock_args)

    await cli.main()

    mock_parse_args.assert_called_once()


@pytest.mark.asyncio
async def test_main_passes_client_config_to_open_session(
    mocker, mock_open_session, mock_repl
):
    mock_args = mocker.Mock()
    mock_args.server_url = "https://custom.app"
    mock_args.debug = False
    mocker.patch("client.cli.parse_args", return_value=mock_args)

    await cli.main()

    mock_open_session.assert_called_once()
    assert isinstance(mock_open_session.call_args.args[0], network_config.ClientConfig)


@pytest.mark.asyncio
async def test_main_debug_flag_uses_memory_storage(
    mocker, mock_open_session, mock_repl
):
    mock_args = mocker.Mock()
    mock_args.server_url = None
    mock_args.debug = True
    mocker.patch("client.cli.parse_args", return_value=mock_args)

    await cli.main()

    config = mock_open_session.call_args.args[0]
    assert config.db_path == ":memory:"
