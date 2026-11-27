"""Tests for ClientConfig."""

# path: client/tests/network/test_config.py

# --- Imports ---

from client.network import config


# --- Tests ---


def test_client_config_structure():
    """ClientConfig has required fields with correct types and defaults."""
    cfg = config.ClientConfig()
    
    assert hasattr(cfg, "server")
    assert isinstance(cfg.server, config.ServerConfig)
    assert hasattr(cfg, "db_path")
    assert isinstance(cfg.db_path, str)
    assert cfg.db_path == ":memory:"
