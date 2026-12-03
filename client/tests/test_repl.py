"""Tests for the client REPL."""

# path: client/tests/test_repl.py

# --- Imports ---

import pytest

from client import repl

# --- Tests ---


@pytest.mark.asyncio
async def test_repl_exits_on_quit(mocker, client_session):
    mock_prompt = mocker.AsyncMock(side_effect=["/quit"])
    mocker.patch.object(
        repl,
        "PromptSession",
        return_value=mocker.MagicMock(prompt_async=mock_prompt),
    )

    client_repl = repl.Repl(client_session)
    await client_repl.run()

    mock_prompt.assert_awaited_once()
