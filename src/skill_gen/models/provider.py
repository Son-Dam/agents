"""LLM provider configuration for FR-035."""
from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, model_validator


class LLMProvider(str, Enum):
    GITHUB_MODELS = "github_models"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    # Native GitHub Copilot SDK backend — uses ~/.copilot/ auth, not GITHUB_API_KEY.
    GITHUB_COPILOT = "github_copilot"


_PROVIDER_BASE_URLS: dict[LLMProvider, str] = {
    LLMProvider.GITHUB_MODELS: "https://models.github.ai/inference",
    LLMProvider.OPENAI: "https://api.openai.com/v1",
    LLMProvider.ANTHROPIC: "https://api.anthropic.com/v1",
    # GITHUB_COPILOT uses the Copilot SDK — no base URL is passed to an HTTP client.
    LLMProvider.GITHUB_COPILOT: "",
}

_PROVIDER_API_KEY_ENVS: dict[LLMProvider, str] = {
    LLMProvider.GITHUB_MODELS: "GITHUB_API_KEY",
    LLMProvider.OPENAI: "OPENAI_API_KEY",
    LLMProvider.ANTHROPIC: "ANTHROPIC_API_KEY",
    # GITHUB_COPILOT authenticates via Copilot SDK state (~/.copilot/); no key env var.
    LLMProvider.GITHUB_COPILOT: "",
}


class ModelConfig(BaseModel):
    """Per-agent/global model selection.

    Precedence when resolving the model for an agent call:
      explicit function arg → per-agent field → default field → agent fallback constant

    For ``github_copilot`` provider the special value ``"auto"`` is accepted and
    passed through to the Copilot SDK without validation.
    """

    default: str | None = None
    investigation: str | None = None
    interview: str | None = None
    generation: str | None = None
    critic: str | None = None
    refiner: str | None = None
    coverage: str | None = None
    composer: str | None = None


class ProviderConfig(BaseModel):
    provider: LLMProvider = LLMProvider.GITHUB_MODELS
    base_url: str | None = None
    api_key_env: str | None = None
    # Deprecated single-value field kept for backward compatibility;
    # use `models.default` for new code.
    default_model: str | None = None
    models: ModelConfig = ModelConfig()
    timeout_seconds: int = 120
    max_retries: int = 3

    @model_validator(mode="after")
    def _resolve_api_key_env(self) -> "ProviderConfig":
        """Default api_key_env to the provider's conventional env var.

        Only applied when the caller did not supply an explicit override, so
        selecting ``openai`` reads ``OPENAI_API_KEY`` (not ``GITHUB_API_KEY``).
        GitHub Copilot uses SDK-managed auth; an empty string is intentional.
        """
        if self.api_key_env is None:
            self.api_key_env = _PROVIDER_API_KEY_ENVS[self.provider]
        return self

    @property
    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url
        return _PROVIDER_BASE_URLS[self.provider]

    def resolve_model(self, agent_name: str, fallback: str) -> str:
        """Return the effective model for *agent_name* following the precedence chain.

        Precedence: per-agent ModelConfig field → ModelConfig.default →
        legacy default_model → *fallback* constant.
        """
        per_agent = getattr(self.models, agent_name, None)
        if per_agent:
            return per_agent
        if self.models.default:
            return self.models.default
        if self.default_model:
            return self.default_model
        return fallback
