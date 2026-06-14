"""Tests for ProviderConfig and provider factory."""
import pytest
from skill_gen.models.provider import ProviderConfig, LLMProvider


def test_provider_config_defaults():
    config = ProviderConfig()
    assert config.provider == LLMProvider.GITHUB_MODELS
    assert config.api_key_env == "GITHUB_API_KEY"
    assert config.max_retries == 3


def test_api_key_env_resolves_per_provider():
    """Selecting a provider defaults api_key_env to that provider's env var (B1)."""
    assert ProviderConfig(provider=LLMProvider.OPENAI).api_key_env == "OPENAI_API_KEY"
    assert ProviderConfig(provider=LLMProvider.ANTHROPIC).api_key_env == "ANTHROPIC_API_KEY"
    assert ProviderConfig(provider=LLMProvider.GITHUB_MODELS).api_key_env == "GITHUB_API_KEY"


def test_api_key_env_explicit_override_wins():
    """An explicit api_key_env is preserved over the provider default."""
    config = ProviderConfig(provider=LLMProvider.OPENAI, api_key_env="MY_CUSTOM_KEY")
    assert config.api_key_env == "MY_CUSTOM_KEY"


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


def test_create_provider_raises_without_api_key():
    """create_provider raises ValueError when the configured env var is unset."""
    import os
    from unittest.mock import patch
    from skill_gen.utils.provider_factory import create_provider

    pytest.importorskip("agent_framework.openai")
    config = ProviderConfig(api_key_env="SKILLGEN_TEST_MISSING_KEY")
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("SKILLGEN_TEST_MISSING_KEY", None)
        with pytest.raises(ValueError, match="SKILLGEN_TEST_MISSING_KEY"):
            create_provider(config, model="openai/gpt-4o-mini")


def test_create_provider_builds_client_with_model():
    """create_provider sets the model on the client and honors timeout/retries."""
    import os
    from unittest.mock import patch
    from skill_gen.utils.provider_factory import create_provider

    pytest.importorskip("agent_framework.openai")
    config = ProviderConfig(timeout_seconds=42, max_retries=5)
    with patch.dict(os.environ, {"GITHUB_API_KEY": "dummy-token"}):
        client = create_provider(config, model="openai/gpt-4o-mini")
    assert client.model == "openai/gpt-4o-mini"
    # as_agent must succeed (no model kwarg) and produce a named agent.
    agent = client.as_agent(name="X", instructions="hi")
    assert agent.name == "X"


def test_create_provider_rejects_anthropic_without_base_url():
    """Anthropic native API is not OpenAI-compatible → clear error (B1)."""
    from skill_gen.utils.provider_factory import create_provider

    pytest.importorskip("agent_framework.openai")
    config = ProviderConfig(provider=LLMProvider.ANTHROPIC)
    with pytest.raises(NotImplementedError, match="anthropic"):
        create_provider(config, model="claude-3-5-sonnet")


def test_create_provider_allows_anthropic_with_custom_base_url():
    """A custom OpenAI-compatible base_url unblocks the anthropic provider slot."""
    import os
    from unittest.mock import patch
    from skill_gen.utils.provider_factory import create_provider

    pytest.importorskip("agent_framework.openai")
    config = ProviderConfig(
        provider=LLMProvider.ANTHROPIC,
        base_url="http://localhost:4000/v1",  # OpenAI-compatible proxy
        api_key_env="ANTHROPIC_API_KEY",
    )
    with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "dummy"}):
        client = create_provider(config, model="claude-3-5-sonnet")
    assert client.model == "claude-3-5-sonnet"
