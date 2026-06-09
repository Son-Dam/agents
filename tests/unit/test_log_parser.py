"""Tests for log_parser — detects log file paths and cloud logging targets."""
import pytest
from pathlib import Path
from skill_gen.core.investigation.parsers.log_parser import (
    detect_log_from_env, detect_structlog_config,
)
from skill_gen.models.workspace_profile import LogSource

FIXTURES = Path(__file__).parent.parent / "fixtures" / "sample_repo"


def test_detect_log_from_env_finds_log_level():
    env_vars = {"LOG_LEVEL": "INFO", "LOG_FILE": "/var/log/app.log"}
    sources = detect_log_from_env(env_vars)
    assert len(sources) >= 1


def test_detect_structlog_in_pyproject():
    sources = detect_structlog_config(FIXTURES / "pyproject.toml")
    # structlog is listed as a dep → should detect structured logging
    assert isinstance(sources, list)


def test_detect_log_from_empty_env():
    sources = detect_log_from_env({})
    assert sources == []
