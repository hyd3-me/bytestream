"""Tests for ServerConfig."""

# path: client/tests/network/test_config.py

# --- Imports ---

import pytest
from pydantic import ValidationError

from client.network import config, types

# --- Tests ---


def test_server_config_accepts_valid_https_url():
    cfg = config.ServerConfig(url="https://example.com")
    assert str(cfg.url) == "https://example.com/"


def test_server_config_defaults_to_internet():
    cfg = config.ServerConfig(url="https://example.com")
    assert cfg.connection_type == types.ConnectionType.INTERNET


def test_server_config_rejects_invalid_url():
    with pytest.raises(ValidationError):
        config.ServerConfig(url="ftp://invalid")


def test_normalize_server_url_adds_scheme():
    result = config.normalize_server_url("custom.app")
    assert result == "https://custom.app"
