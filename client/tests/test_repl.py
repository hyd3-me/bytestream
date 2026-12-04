"""Tests for the client REPL."""

# path: client/tests/test_repl.py

# --- Imports ---

import pytest

from client import repl
from client.network import types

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


def test_toolbar_shows_current_states(mock_prompt, client_session):
    client_session.default_transport.state = types.ConnectionState.CONNECTED

    repl.Repl(client_session)

    toolbar = repl.PromptSession.call_args.kwargs.get("bottom_toolbar")
    assert callable(toolbar), "PromptSession must receive a bottom_toolbar callable"

    text = str(toolbar())
    assert types.ConnectionState.CONNECTED.value in text
    assert client_session.state.value in text


@pytest.mark.asyncio
async def test_auth_state_change_triggers_redraw(mock_prompt, client_session):
    repl.Repl(client_session)
    invalidate = repl.PromptSession.return_value.app.invalidate

    await client_session._on_auth_ok()

    invalidate.assert_called_once()


def test_transport_state_change_triggers_redraw(mock_prompt, client_session):
    repl.Repl(client_session)
    invalidate = repl.PromptSession.return_value.app.invalidate
    transport = client_session.default_transport

    transport.on_state_change.assert_called_once()
    callback = transport.on_state_change.call_args.args[0]
    callback(types.ConnectionState.CONNECTED)

    invalidate.assert_called_once()
