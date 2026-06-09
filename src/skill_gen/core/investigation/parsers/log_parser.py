"""Detect log sources from configuration and dependencies."""
from __future__ import annotations
import tomllib
from pathlib import Path
from skill_gen.models.workspace_profile import LogSource

_LOG_ENV_PATTERNS = {"LOG_FILE", "LOG_PATH", "APP_LOG", "ERROR_LOG"}


def detect_log_from_env(env_vars: dict[str, str]) -> list[LogSource]:
    sources: list[LogSource] = []

    for key, value in env_vars.items():
        upper_key = key.upper()
        if upper_key in _LOG_ENV_PATTERNS and value:
            sources.append(LogSource(
                id=f"env-log-{key.lower()}",
                log_type="file",
                file_paths=[value],
                detection_evidence=[f"env var {key}"],
            ))
        # Cloud logging indicators
        if any(ck in upper_key for ck in ("GCP_PROJECT", "GOOGLE_CLOUD")):
            if not any(s.cloud_target for s in sources):
                sources.append(LogSource(
                    id="gcp-cloud-logging",
                    log_type="cloud_logging",
                    cloud_target=value,
                    detection_evidence=[f"env var {key}"],
                ))

    return sources


def detect_structlog_config(pyproject_path: Path) -> list[LogSource]:
    if not pyproject_path.exists():
        return []
    try:
        data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    except Exception:
        return []

    deps_str = str(data.get("project", {}).get("dependencies", []))
    if "structlog" in deps_str.lower():
        return [LogSource(
            id="structlog-json",
            log_type="structured",
            log_format="json",
            detection_evidence=["pyproject.toml"],
        )]
    return []
