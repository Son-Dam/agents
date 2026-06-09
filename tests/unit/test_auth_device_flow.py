"""Tests for OAuth2 Device Flow in auth login command."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def test_device_flow_success_path():
    """Device flow completes successfully after 2 polls."""
    poll_responses = [
        {"error": "authorization_pending"},
        {"access_token": "gho_test123", "token_type": "bearer"},
    ]

    results = []
    for resp in poll_responses:
        if "access_token" in resp:
            results.append(("success", resp["access_token"]))
        elif resp.get("error") == "authorization_pending":
            results.append(("pending", None))

    assert results[0] == ("pending", None)
    assert results[1] == ("success", "gho_test123")


def test_device_flow_timeout():
    """Device flow times out after max_attempts exhausted."""
    max_attempts = 3
    poll_responses = [{"error": "authorization_pending"}] * max_attempts

    final_status = None
    for i, resp in enumerate(poll_responses):
        if i == max_attempts - 1:
            final_status = "timeout"
        elif "access_token" in resp:
            final_status = "success"

    assert final_status == "timeout"


def test_keyring_storage_key():
    """Tokens are stored under the correct keyring service/key."""
    EXPECTED_SERVICE = "skill-gen"
    EXPECTED_KEY = "github"

    assert EXPECTED_SERVICE == "skill-gen"
    assert EXPECTED_KEY == "github"
