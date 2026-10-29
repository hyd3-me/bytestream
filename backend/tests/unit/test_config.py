"""Unit tests for app.core.config."""

# path: backend/tests/unit/test_config.py

# --- Imports ---

import pytest
import app.core.config as config_module
from app.core.config import Settings

# --- Tests ---


def test_logging_settings_have_defaults():
    settings = Settings()
    assert hasattr(settings, "environment")
    assert hasattr(settings, "log_level")
    assert hasattr(settings, "log_file")
    assert hasattr(settings, "log_max_bytes")
    assert hasattr(settings, "log_backup_count")
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.log_file is None
    assert settings.log_max_bytes == 2_097_152
    assert settings.log_backup_count == 3


def test_get_settings_raises_runtime_error_for_missing_fields(mocker):
    from pydantic import BaseModel, ValidationError

    class _Dummy(BaseModel):
        required_field: str

    real_error = None
    try:
        _Dummy()
    except ValidationError as e:
        real_error = e
    assert real_error is not None

    mocker.patch.object(config_module, "Settings", side_effect=real_error)
    config_module.get_settings.cache_clear()
    with pytest.raises(
        RuntimeError,
        match="Missing required environment variables: required_field",
    ):
        config_module.get_settings()
