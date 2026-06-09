"""Tests for ProviderConfig and provider factory."""
import pytest
from skill_gen.models.provider import ProviderConfig, LLMProvider


def test_provider_config_defaults():
    config = ProviderConfig()
    assert config.provider == LLMProvider.GITHUB_MODELS
    assert config.api_key_env == "GITHUB_API_KEY"
    assert config.max_retries == 3


def test_resolved_base_url_github_models():
    config = ProviderConfig(provider=LLMProvider.GITHUB_MODELS)
    assert config.resolved_base_url == "https://models.github.ai/inference"


def test_resolved_base_url_openai():
    config = ProviderConfig(provider=LLMProvider.OPENAI)
    assert config.resolved_base_url == "https://api.openai.com/v1"


def test_resolved_base_url_anthropic():
    config = ProviderConfig(provider=LLMProvider.ANTHROPIC)
    assert config.resolved_base_url == "https://api.anthropic.com/v1"


def test_custom_base_url_overrides():
    config = ProviderConfig(
        provider=LLMProvider.OPENAI,
        base_url="http://localhost:11434/v1",  # Ollama
    )
    assert config.resolved_base_url == "http://localhost:11434/v1"
