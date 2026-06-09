"""Non-LLM credential injector (FR-024 security).
NO LLM CALLS — pure string substitution only.
Resolved values MUST NOT be logged.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

_TOKEN_RE = re.compile(r"\{\{([A-Z_][A-Z0-9_]*)\}\}")


def inject_credentials(
    content: str,
    env_file: Path | None = None,
    fail_on_missing: bool = False,
    env_override: dict[str, str] | None = None,
) -> str:
    """
    Replace {{TOKEN}} patterns with resolved values.
    Priority: env_override > env_file > os.environ > leave unchanged / raise
    SECURITY: Never logs resolved values.
    """
    env_from_file = _load_dotenv(env_file) if env_file else {}
    env = {**env_from_file, **(env_override or {})}

    def replace(match: re.Match) -> str:  # type: ignore[type-arg]
        token = match.group(1)
        value = env.get(token) or os.environ.get(token)
        if value is None:
            if fail_on_missing:
                raise ValueError(f"Unresolved token: {token}")
            return match.group(0)  # leave unchanged
        # SECURITY: value intentionally not logged
        return value

    return _TOKEN_RE.sub(replace, content)


def list_tokens(content: str) -> list[str]:
    """Return all {{TOKEN}} names found in content."""
    return [m.group(1) for m in _TOKEN_RE.finditer(content)]


def _load_dotenv(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    env: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, _, value = line.partition("=")
            # Strip quotes
            value = value.strip().strip('"').strip("'")
            env[key.strip()] = value
    return env
