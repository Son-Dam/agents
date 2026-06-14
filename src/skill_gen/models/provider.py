"""LLM provider configuration for FR-035."""
from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, model_validator


class LLMProvider(str, Enum):
    GITHUB_MODELS = "github_models"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


_PROVIDER_BASE_URLS: dict[LLMProvider, str] = {
    LLMProvider.GITHUB_MODELS: "https://models.github.ai/inference",
    LLMProvider.OPENAI: "https://api.openai.com/v1",
    LLMProvider.ANTHROPIC: "https://api.anthropic.com/v1",
}

_PROVIDER_API_KEY_ENVS: dict[LLMProvider, str] = {
    LLMProvider.GITHUB_MODELS: "GITHUB_API_KEY",
    LLMProvider.OPENAI: "OPENAI_API_KEY",
    LLMProvider.ANTHROPIC: "ANTHROPIC_API_KEY",
}


class ProviderConfig(BaseModel):
    provider: LLMProvider = LLMProvider.GITHUB_MODELS
    base_url: str | None = None
    api_key_env: str | None = None
    default_model: str | None = None
    timeout_seconds: int = 120
    max_retries: int = 3

    @model_validator(mode="after")
    def _resolve_api_key_env(self) -> "ProviderConfig":
        """Default api_key_env to the provider's conventional env var.

        Only applied when the caller did not supply an explicit override, so
        selecting ``openai`` reads ``OPENAI_API_KEY`` (not ``GITHUB_API_KEY``).
        """
        if self.api_key_env is None:
            self.api_key_env = _PROVIDER_API_KEY_ENVS[self.provider]
        return self

    @property
    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url
        return _PROVIDER_BASE_URLS[self.provider]
