"""Unified provider/model configuration loader.

Priority chain (highest to lowest):
  1. Explicit CLI arguments passed to ``resolve_provider_config``
  2. ``SKILL_GEN_PROVIDER`` / ``SKILL_GEN_MODEL`` / ``SKILL_GEN_MODEL_<AGENT>`` env vars
  3. ``.skill-gen.yaml`` config file (auto-discovered from cwd or explicit path)
  4. Per-provider defaults hard-coded in ``ProviderConfig``

Usage::

    config = resolve_provider_config(
        provider_arg="github_models",
        base_url_arg=None,
        config_path=Path(".skill-gen.yaml"),
        model_arg="openai/gpt-4o",
        model_overrides={"critic": "openai/o4-mini"},
    )

The returned ``ProviderConfig`` is the canonical runtime object forwarded to
every agent wrapper; none of the agent wrappers need to know about YAML or
environment variables.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from skill_gen.models.provider import LLMProvider, ModelConfig, ProviderConfig
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_YAML_FILE_NAMES = (".skill-gen.yaml", ".skill-gen.yml")

# Env var names
_ENV_PROVIDER = "SKILL_GEN_PROVIDER"
_ENV_MODEL_GLOBAL = "SKILL_GEN_MODEL"
# Per-agent: SKILL_GEN_MODEL_INVESTIGATION, SKILL_GEN_MODEL_GENERATION, …
_AGENT_ENV_PREFIX = "SKILL_GEN_MODEL_"

_AGENT_NAMES = ("investigation", "interview", "generation", "critic", "refiner", "coverage", "composer")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def resolve_provider_config(
    provider_arg: str | None = None,
    base_url_arg: str | None = None,
    api_key_env_arg: str | None = None,
    config_path: Path | None = None,
    model_arg: str | None = None,
    model_overrides: dict[str, str] | None = None,
) -> ProviderConfig:
    """Build a ``ProviderConfig`` by merging all configuration sources.

    Parameters
    ----------
    provider_arg:
        Value of ``--provider`` CLI flag, or ``None`` to defer to lower sources.
    base_url_arg:
        Value of ``--provider-base-url`` CLI flag.
    api_key_env_arg:
        Value of ``--provider-api-key-env`` CLI flag.
    config_path:
        Explicit path to ``.skill-gen.yaml``. When ``None`` the file is
        auto-discovered starting from the current working directory.
    model_arg:
        Value of ``--model`` CLI flag — global override for every agent.
    model_overrides:
        Dict of per-agent model overrides from ``--model-generation``,
        ``--model-critic``, etc.  Keys match ``ModelConfig`` field names.
    """
    # Step 1: load YAML base (lowest priority structural source)
    yaml_cfg = _load_yaml(config_path)

    # Step 2: determine provider
    provider_str = (
        provider_arg
        or os.environ.get(_ENV_PROVIDER)
        or yaml_cfg.get("provider")
        or "github_models"
    )
    try:
        provider = LLMProvider(provider_str)
    except ValueError:
        logger.warning("unknown_provider", value=provider_str, fallback="github_models")
        provider = LLMProvider.GITHUB_MODELS

    # Step 3: base_url
    base_url = (
        base_url_arg
        or yaml_cfg.get("base_url")
        or None
    )

    # Step 4: api_key_env
    api_key_env = (
        api_key_env_arg
        or yaml_cfg.get("api_key_env")
        or None  # ProviderConfig validator fills in the default per provider
    )

    # Step 5: timeout / retries from YAML
    timeout_seconds: int = int(yaml_cfg.get("timeout_seconds", 120))
    max_retries: int = int(yaml_cfg.get("max_retries", 3))

    # Step 6: assemble ModelConfig — precedence inside each field:
    #   CLI per-agent flag > SKILL_GEN_MODEL_<AGENT> env > YAML models.<agent>
    #   CLI global --model > SKILL_GEN_MODEL env > YAML models.default
    yaml_models: dict[str, Any] = yaml_cfg.get("models", {}) or {}

    global_model = (
        model_arg
        or os.environ.get(_ENV_MODEL_GLOBAL)
        or yaml_models.get("default")
        or None
    )

    def _resolve_agent_model(agent: str) -> str | None:
        override_key = agent.upper()
        return (
            (model_overrides or {}).get(agent)
            or os.environ.get(f"{_AGENT_ENV_PREFIX}{override_key}")
            or yaml_models.get(agent)
            or None
        )

    models = ModelConfig(
        default=global_model,
        investigation=_resolve_agent_model("investigation"),
        interview=_resolve_agent_model("interview"),
        generation=_resolve_agent_model("generation"),
        critic=_resolve_agent_model("critic"),
        refiner=_resolve_agent_model("refiner"),
        coverage=_resolve_agent_model("coverage"),
        composer=_resolve_agent_model("composer"),
    )

    # Step 7: legacy default_model field — set only if no ModelConfig.default
    legacy_default = yaml_cfg.get("default_model") or None

    return ProviderConfig(
        provider=provider,
        base_url=base_url,
        api_key_env=api_key_env,
        default_model=legacy_default if not global_model else None,
        models=models,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
    )


# ---------------------------------------------------------------------------
# YAML loader
# ---------------------------------------------------------------------------

def _load_yaml(config_path: Path | None) -> dict[str, Any]:
    """Return config dict from a YAML file, or empty dict if not found."""
    path = _find_yaml(config_path)
    if path is None:
        return {}
    try:
        import yaml  # pyyaml is a declared project dependency

        with path.open("r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        if not isinstance(data, dict):
            return {}
        logger.debug("config_loaded", path=str(path))
        return data
    except Exception as exc:
        logger.warning("config_load_failed", path=str(path), error=str(exc))
        return {}


def _find_yaml(explicit: Path | None) -> Path | None:
    """Return the config file path to use, or None if not found."""
    if explicit is not None:
        return explicit if explicit.exists() else None
    cwd = Path.cwd()
    for name in _YAML_FILE_NAMES:
        candidate = cwd / name
        if candidate.exists():
            return candidate
    return None
