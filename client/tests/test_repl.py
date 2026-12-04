"""Tests for the client REPL."""

# path: client/tests/test_repl.py

# --- Imports ---

import pytest

from client import repl
from client.network import types

# --- Tests ---


@pytest.mark.asyncio
async def test_repl_exits_on_quit(client_repl, mock_prompt):
    mock_prompt.side_effect = ["/quit"]

    await client_repl.run()

    mock_prompt.assert_awaited_once()


@pytest.mark.asyncio
async def test_repl_exits_on_eof(client_repl, mock_prompt):
    mock_prompt.side_effect = EOFError

    await client_repl.run()

    mock_prompt.assert_awaited_once()


@pytest.mark.asyncio
async def test_repl_continues_on_keyboard_interrupt(client_repl, mock_prompt):
    mock_prompt.side_effect = [KeyboardInterrupt, "/quit"]

    try:
        await client_repl.run()
    except KeyboardInterrupt:
        pytest.fail("REPL must continue after Ctrl+C, not propagate")

    assert mock_prompt.await_count == 2


def test_toolbar_shows_current_states(client_repl):
    client_repl.session.default_transport.state = types.ConnectionState.CONNECTED

    toolbar = repl.PromptSession.call_args.kwargs.get("bottom_toolbar")
    assert callable(toolbar), "PromptSession must receive a bottom_toolbar callable"

    text = str(toolbar())
    assert types.ConnectionState.CONNECTED.value in text
    assert client_repl.session.state.value in text


@pytest.mark.asyncio
async def test_auth_state_change_triggers_redraw(client_repl):
    invalidate = repl.PromptSession.return_value.app.invalidate

    await client_repl.session._on_auth_ok()

    invalidate.assert_called_once()


def test_transport_state_change_triggers_redraw(client_repl):
    invalidate = repl.PromptSession.return_value.app.invalidate
    transport = client_repl.session.default_transport

    transport.on_state_change.assert_called_once()
    callback = transport.on_state_change.call_args.args[0]
    callback(types.ConnectionState.CONNECTED)

    invalidate.assert_called_once()
