"""Tests for logging setup."""

# path: client/tests/test_logging_setup.py

# --- Imports ---

import json
import logging
import sys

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


def test_jsonl_formatter_includes_ctx_when_provided(log_record):
    record = log_record()
    record.ctx = {"host": "localhost"}

    payload = json.loads(logging_setup.JsonlFormatter().format(record))

    assert payload.get("ctx") == {"host": "localhost"}


def test_jsonl_formatter_omits_ctx_when_absent(log_record):
    record = log_record()

    payload = json.loads(logging_setup.JsonlFormatter().format(record))

    assert "ctx" not in payload


def test_terminal_logging_replaces_streams_inside_and_restores_on_exit():
    original_stdout = sys.stdout
    original_stderr = sys.stderr

    with logging_setup.terminal_logging():
        assert sys.stdout is not original_stdout
        assert sys.stderr is not original_stderr

    assert sys.stdout is original_stdout
    assert sys.stderr is original_stderr

def test_terminal_logging_routes_log_output_to_proxy():
    captured = []

    with logging_setup.terminal_logging() as proxy:
        proxy.write = captured.append
        logging.getLogger("demo").info("hello")

    assert len(captured) == 1
    assert "hello" in captured[0]
