"""Logging setup: JSONL formatting and terminal-safe output routing."""

# path: client/logging_setup.py

# --- Imports ---

import json
import logging
from datetime import datetime, timezone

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
