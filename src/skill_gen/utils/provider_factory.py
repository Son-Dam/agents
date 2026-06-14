"""LLM provider factory — creates an MAF chat client for any provider."""
from __future__ import annotations
import os
from skill_gen.models.provider import ProviderConfig, LLMProvider

try:
    from agent_framework.openai import OpenAIChatCompletionClient as _OpenAIChatCompletionClient
    from openai import AsyncOpenAI as _AsyncOpenAI
    _MAF_AVAILABLE = True
except ImportError:
    _OpenAIChatCompletionClient = None  # type: ignore[assignment,misc]
    _AsyncOpenAI = None  # type: ignore[assignment,misc]
    _MAF_AVAILABLE = False


def llm_available(config: ProviderConfig | None = None) -> bool:
    """Return True when LLM enrichment can be attempted.

    Requires both the MAF client library and a non-empty API key for the
    configured provider. Used to gate optional LLM enrichment so the
    deterministic path stays silent (no warnings) when no credentials exist.
    """
    if not _MAF_AVAILABLE:
        return False
    if config is None:
        config = ProviderConfig()
    return bool(os.environ.get(config.api_key_env or "", ""))


def create_provider(config: ProviderConfig | None = None, model: str | None = None):  # type: ignore[return]
    """Create an MAF chat client for the given provider config and model.

    The MAF ``OpenAIChatCompletionClient`` constructor does not accept
    ``timeout`` or ``max_retries``; those are applied at the HTTP layer via an
    ``AsyncOpenAI`` instance so the values from ``ProviderConfig`` are honored.
    The model is set on the client (``as_agent`` does not accept a model).
    """
    if config is None:
        config = ProviderConfig()

    if not _MAF_AVAILABLE:
        raise RuntimeError(
            "MAF not installed. Install agent-framework-openai to use LLM features."
        )

    # Anthropic's native API is not OpenAI-compatible, and skill-gen ships only an
    # OpenAI-compatible client. Fail clearly instead of silently pointing the OpenAI
    # client at an incompatible endpoint. A custom OpenAI-compatible base_url is allowed.
    if config.provider == LLMProvider.ANTHROPIC and not config.base_url:
        raise NotImplementedError(
            "The 'anthropic' provider is not supported: skill-gen uses an "
            "OpenAI-compatible client and Anthropic's native API is not "
            "OpenAI-compatible. Use 'github_models' or 'openai', or supply an "
            "OpenAI-compatible '--base-url'."
        )

    api_key = os.environ.get(config.api_key_env or "", "")
    if not api_key:
        raise ValueError(
            f"API key env var {config.api_key_env!r} is not set. "
            "Run 'skill-gen auth login' or set the env var manually."
        )

    async_client = _AsyncOpenAI(  # type: ignore[misc]
        api_key=api_key,
        base_url=config.resolved_base_url,
        timeout=config.timeout_seconds,
        max_retries=config.max_retries,
    )

    return _OpenAIChatCompletionClient(  # type: ignore[misc]
        model=model or config.default_model or "",
        async_client=async_client,
    )
