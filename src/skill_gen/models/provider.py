"""LLM provider configuration for FR-035."""
from __future__ import annotations
from enum import Enum
from pydantic import BaseModel


class LLMProvider(str, Enum):
    GITHUB_MODELS = "github_models"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


_PROVIDER_BASE_URLS: dict[LLMProvider, str] = {
    LLMProvider.GITHUB_MODELS: "https://models.github.ai/inference",
    LLMProvider.OPENAI: "https://api.openai.com/v1",
    LLMProvider.ANTHROPIC: "https://api.anthropic.com/v1",
}


class ProviderConfig(BaseModel):
    provider: LLMProvider = LLMProvider.GITHUB_MODELS
    base_url: str | None = None
    api_key_env: str = "GITHUB_API_KEY"
    default_model: str | None = None
    timeout_seconds: int = 120
    max_retries: int = 3

    @property
    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url
        return _PROVIDER_BASE_URLS[self.provider]
