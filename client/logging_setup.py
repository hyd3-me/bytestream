"""Logging setup: JSONL formatting and terminal-safe output routing."""

# path: client/logging_setup.py

# --- Imports ---

import json
import logging
import sys
from contextlib import contextmanager
from datetime import datetime, timezone

from prompt_toolkit.patch_stdout import StdoutProxy

# --- Public API ---


class JsonlFormatter(logging.Formatter):
    _LEVELS = {
        logging.DEBUG: "D",
        logging.INFO: "I",
        logging.WARNING: "W",
        logging.ERROR: "E",
        logging.CRITICAL: "E",
    }

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "lvl": self._LEVELS.get(record.levelno, "I"),
            "mod": record.name,
            "msg": record.getMessage().replace("\n", " "),
        }
        ctx = getattr(record, "ctx", None)
        if ctx:
            payload["ctx"] = ctx
        return json.dumps(payload, ensure_ascii=False)


@contextmanager
def terminal_logging(level: int = logging.INFO):
    yield
