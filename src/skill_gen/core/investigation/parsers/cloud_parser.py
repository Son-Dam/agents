"""Detect cloud providers from env files and configuration."""
from __future__ import annotations
import re
from pathlib import Path
from skill_gen.models.workspace_profile import CloudProvider, CloudProviderType

_GCP_PATTERNS = re.compile(r'GCP_|GOOGLE_CLOUD_|GCLOUD_', re.I)
_AWS_PATTERNS = re.compile(r'AWS_', re.I)
_AZURE_PATTERNS = re.compile(r'AZURE_', re.I)


def parse_env_file(path: Path) -> dict[str, str]:
    """Parse a .env or .env.example file into a dict of key→value."""
    if not path.exists():
        return {}
    env_vars: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            env_vars[key.strip()] = value.strip()
    return env_vars


def detect_cloud_from_env(env_vars: dict[str, str]) -> list[CloudProvider]:
    providers: list[CloudProvider] = []
    gcp_project: str | None = None

    for key, value in env_vars.items():
        if _GCP_PATTERNS.search(key):
            if "PROJECT" in key.upper():
                gcp_project = value

    if gcp_project or any(_GCP_PATTERNS.search(k) for k in env_vars):
        providers.append(CloudProvider(
            provider_type=CloudProviderType.GCP,
            project_id=gcp_project,
            cli_tool="gcloud",
            detection_evidence=[f"env var {'GCP_PROJECT_ID' if gcp_project else 'GCP_*'}"],
        ))

    if any(_AWS_PATTERNS.search(k) for k in env_vars):
        providers.append(CloudProvider(
            provider_type=CloudProviderType.AWS,
            cli_tool="aws",
            detection_evidence=["env var AWS_*"],
        ))

    if any(_AZURE_PATTERNS.search(k) for k in env_vars):
        providers.append(CloudProvider(
            provider_type=CloudProviderType.AZURE,
            cli_tool="az",
            detection_evidence=["env var AZURE_*"],
        ))

    return providers
