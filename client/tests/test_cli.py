"""Tests for client CLI."""

# path: client/tests/test_cli.py

# --- Imports ---

import pytest

from client import cli

# --- Tests ---


@pytest.mark.asyncio
async def test_run_repl_exits_on_quit(mocker, client_session):
    mock_ainput = mocker.patch("aioconsole.ainput", return_value="/quit")

    await cli.run_repl(client_session)

    mock_ainput.assert_awaited_once()


@pytest.mark.asyncio
async def test_main_runs_repl(mocker):
    mock_args = mocker.Mock()
    mock_args.server_url = None
    mock_args.debug = False
    mocker.patch("client.cli.parse_args", return_value=mock_args)

    mock_run_repl = mocker.patch("client.cli.run_repl", new_callable=mocker.AsyncMock)
    mock_client_session = mocker.patch("client.cli.ClientSession")
    mock_client_session.return_value.__aenter__ = mocker.AsyncMock()
    mock_client_session.return_value.__aexit__ = mocker.AsyncMock()

    await cli.main()

    mock_run_repl.assert_awaited_once()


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
async def test_main_calls_parse_args(mocker):
    mock_args = mocker.Mock()
    mock_args.server_url = None
    mock_args.debug = False
    mock_parse_args = mocker.patch("client.cli.parse_args", return_value=mock_args)

    mocker.patch("client.cli.run_repl", new_callable=mocker.AsyncMock)
    mock_client_session = mocker.patch("client.cli.ClientSession")
    mock_client_session.return_value.__aenter__ = mocker.AsyncMock()
    mock_client_session.return_value.__aexit__ = mocker.AsyncMock()

    await cli.main()

    mock_parse_args.assert_called_once()
