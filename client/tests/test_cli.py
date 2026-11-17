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
