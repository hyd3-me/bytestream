"""Tests for the client REPL."""

# path: client/tests/test_repl.py

# --- Imports ---

import pytest

from client import repl

# --- Tests ---


@pytest.mark.asyncio
async def test_repl_exits_on_quit(mock_prompt, client_session):
    mock_prompt.side_effect = ["/quit"]

    client_repl = repl.Repl(client_session)
    await client_repl.run()

    mock_prompt.assert_awaited_once()


@pytest.mark.asyncio
async def test_repl_exits_on_eof(mock_prompt, client_session):
    mock_prompt.side_effect = EOFError

    client_repl = repl.Repl(client_session)
    await client_repl.run()

    mock_prompt.assert_awaited_once()


@pytest.mark.asyncio
async def test_repl_continues_on_keyboard_interrupt(mock_prompt, client_session):
    mock_prompt.side_effect = [KeyboardInterrupt, "/quit"]

    client_repl = repl.Repl(client_session)
    try:
        await client_repl.run()
    except KeyboardInterrupt:
        pytest.fail("REPL must continue after Ctrl+C, not propagate")

    assert mock_prompt.await_count == 2
