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

# Native Copilot SDK — optional extra `copilot`. Loaded lazily in create_copilot_agent().
_COPILOT_SDK_AVAILABLE: bool | None = None  # None = not yet checked


def _check_copilot_sdk() -> bool:
    global _COPILOT_SDK_AVAILABLE
    if _COPILOT_SDK_AVAILABLE is None:
        try:
            import agent_framework.github  # noqa: F401
            _COPILOT_SDK_AVAILABLE = True
        except ImportError:
            _COPILOT_SDK_AVAILABLE = False
    return bool(_COPILOT_SDK_AVAILABLE)


def llm_available(config: ProviderConfig | None = None) -> bool:
    """Return True when LLM enrichment can be attempted.

    For ``github_copilot`` provider this checks that the native Copilot SDK
    is installed (auth state is managed by the SDK itself, not an env var).
    For all other providers it requires a non-empty API key env var.
    """
    if config is None:
        config = ProviderConfig()

    if config.provider == LLMProvider.GITHUB_COPILOT:
        return _check_copilot_sdk()

    if not _MAF_AVAILABLE:
        return False
    return bool(os.environ.get(config.api_key_env or "", ""))


def create_provider(config: ProviderConfig | None = None, model: str | None = None):  # type: ignore[return]
    """Create an MAF chat client for the given provider config and model.

    The MAF ``OpenAIChatCompletionClient`` constructor does not accept
    ``timeout`` or ``max_retries``; those are applied at the HTTP layer via an
    ``AsyncOpenAI`` instance so the values from ``ProviderConfig`` are honored.
    The model is set on the client (``as_agent`` does not accept a model).

    For the ``github_copilot`` provider this function raises ``TypeError`` —
    callers should use :func:`create_copilot_agent` directly.
    """
    if config is None:
        config = ProviderConfig()

    if config.provider == LLMProvider.GITHUB_COPILOT:
        raise TypeError(
            "Use create_copilot_agent() for the 'github_copilot' provider; "
            "create_provider() creates an OpenAI-compatible HTTP client."
        )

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


def create_copilot_agent(
    name: str,
    instructions: str,
    model_id: str | None = None,
):  # type: ignore[return]
    """Create a native GitHub Copilot MAF agent.

    Requires the ``copilot`` optional extra:
      ``pip install workspace-skill-gen[copilot]``
    or:
      ``uv add agent-framework-github-copilot``

    The *model_id* is passed directly to the SDK. Pass ``"auto"`` (or omit) to
    let Copilot select the best available model. Copilot will raise if the
    requested model is unavailable for your plan/policy.
    """
    if not _check_copilot_sdk():
        raise RuntimeError(
            "The 'github_copilot' provider requires the native Copilot SDK. "
            "Install it with: uv add agent-framework-github-copilot  "
            "(or pip install workspace-skill-gen[copilot])"
        )

    from agent_framework.github import GitHubCopilotAgent  # type: ignore[import]

    effective_model: str = model_id or os.environ.get("COPILOT_MODEL", "auto")
    return GitHubCopilotAgent(  # type: ignore[return-value]
        name=name,
        instructions=instructions,
        model=effective_model,
    )
