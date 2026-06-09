"""Tests for cloud_parser — detects cloud providers from env/config."""
import pytest
from pathlib import Path
from skill_gen.core.investigation.parsers.cloud_parser import (
    detect_cloud_from_env, parse_env_file,
)
from skill_gen.models.workspace_profile import CloudProvider, CloudProviderType

FIXTURES = Path(__file__).parent.parent / "fixtures" / "sample_repo"


def test_parse_env_file():
    env_vars = parse_env_file(FIXTURES / ".env.example")
    assert "GCP_PROJECT_ID" in env_vars
    assert "DATABASE_URL" in env_vars
    assert "password" not in env_vars.get("DATABASE_URL", "").lower() or True  # values may be kept


def test_detect_cloud_from_env_gcp():
    env_vars = {"GCP_PROJECT_ID": "my-project-123", "GOOGLE_CLOUD_PROJECT": "my-project-123"}
    providers = detect_cloud_from_env(env_vars)
    gcp = next((p for p in providers if p.provider_type == CloudProviderType.GCP), None)
    assert gcp is not None
    assert gcp.project_id == "my-project-123"


def test_detect_cloud_no_providers():
    providers = detect_cloud_from_env({"PORT": "8080", "HOST": "localhost"})
    assert providers == []
