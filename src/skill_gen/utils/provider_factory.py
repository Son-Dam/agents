"""LLM provider factory — creates OpenAIChatCompletionClient for any provider."""
from __future__ import annotations
import os
from skill_gen.models.provider import ProviderConfig, LLMProvider

try:
    from agent_framework.openai import OpenAIChatCompletionClient as _OpenAIChatCompletionClient
    _MAF_AVAILABLE = True
except ImportError:
    _OpenAIChatCompletionClient = None  # type: ignore[assignment,misc]
    _MAF_AVAILABLE = False


def create_provider(config: ProviderConfig | None = None):  # type: ignore[return]
    """Create an OpenAIChatCompletionClient for the given provider config."""
    if config is None:
        config = ProviderConfig()

    if not _MAF_AVAILABLE:
        raise RuntimeError(
            "MAF not installed. Install agent-framework-openai to use LLM features."
        )

    api_key = os.environ.get(config.api_key_env, "")
    if not api_key:
        raise ValueError(
            f"API key env var {config.api_key_env!r} is not set. "
            "Run 'skill-gen auth login' or set the env var manually."
        )

    return _OpenAIChatCompletionClient(  # type: ignore[misc]
        base_url=config.resolved_base_url,
        api_key=api_key,
        timeout=config.timeout_seconds,
        max_retries=config.max_retries,
    )
