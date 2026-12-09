"""Tests for logging setup."""

# path: client/tests/test_logging_setup.py

# --- Imports ---

import json
import logging

from client import logging_setup

# --- Tests ---


def test_jsonl_formatter_emits_required_fields():
    record = logging.LogRecord(
        name="client.session",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="connected",
        args=(),
        exc_info=None,
    )

    line = logging_setup.JsonlFormatter().format(record)

    assert line is not None, "formatter must return a JSON line"
    payload = json.loads(line)
    assert payload["mod"] == "client.session"
    assert payload["lvl"] == "I"
    assert payload["msg"] == "connected"
    assert "ts" in payload

def test_jsonl_formatter_flattens_newlines():
    record = logging.LogRecord(
        name="client.session",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="multi\nline message",
        args=(),
        exc_info=None,
    )

    line = logging_setup.JsonlFormatter().format(record)

    payload = json.loads(line)
    assert payload["msg"] == "multi line message"

def test_jsonl_formatter_includes_ctx_when_provided():
    record_with_ctx = logging.LogRecord(
        name="client.session",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="connected",
        args=(),
        exc_info=None,
    )
    record_with_ctx.ctx = {"host": "localhost"}

    record_without_ctx = logging.LogRecord(
        name="client.session",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="connected",
        args=(),
        exc_info=None,
    )

    formatter = logging_setup.JsonlFormatter()
    with_ctx = json.loads(formatter.format(record_with_ctx))
    without_ctx = json.loads(formatter.format(record_without_ctx))

    assert with_ctx.get("ctx") == {"host": "localhost"}
    assert "ctx" not in without_ctx
