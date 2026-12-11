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


def test_client_config_defaults_to_persistent_db(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    cfg = config.ClientConfig()

    assert cfg.db_path == str(tmp_path / "bytestream" / "client.db")


def test_client_config_debug_uses_memory_db():
    cfg = config.ClientConfig(debug=True)

    assert cfg.db_path == ":memory:"
