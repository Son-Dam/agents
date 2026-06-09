"""Tests for credential injector."""
import logging
import pytest
from pathlib import Path
from skill_gen.core.injection.injector import inject_credentials, list_tokens


def test_inject_from_env(monkeypatch):
    monkeypatch.setenv("MY_API_KEY", "secret-value-123")
    content = "Authorization: Bearer {{MY_API_KEY}}"
    result = inject_credentials(content, env_override={"MY_API_KEY": "secret-value-123"})
    assert "secret-value-123" in result
    assert "{{MY_API_KEY}}" not in result


def test_inject_missing_token_left_unchanged():
    content = "Use {{MISSING_TOKEN}} here"
    result = inject_credentials(content, fail_on_missing=False)
    assert "{{MISSING_TOKEN}}" in result


def test_inject_missing_token_raises_when_fail_on_missing():
    content = "Use {{MISSING_TOKEN}} here"
    with pytest.raises(ValueError, match="MISSING_TOKEN"):
        inject_credentials(content, fail_on_missing=True)


def test_inject_from_dotenv(tmp_path):
    dotenv = tmp_path / ".env"
    dotenv.write_text("DB_PASS=supersecret\n")
    content = "psql postgresql://user:{{DB_PASS}}@localhost/db"
    result = inject_credentials(content, env_file=dotenv)
    assert "supersecret" in result


def test_list_tokens():
    content = "Use {{TOKEN_A}} and {{TOKEN_B}} here"
    tokens = list_tokens(content)
    assert "TOKEN_A" in tokens
    assert "TOKEN_B" in tokens


def test_inject_does_not_log_resolved_values(monkeypatch, caplog):
    """Security: resolved values must not appear in logs."""
    monkeypatch.setenv("SECRET_KEY", "ultra-secret-value")
    content = "api_key={{SECRET_KEY}}"
    with caplog.at_level(logging.DEBUG):
        inject_credentials(content, env_override={"SECRET_KEY": "ultra-secret-value"})
    for record in caplog.records:
        assert "ultra-secret-value" not in record.getMessage()
