"""Tests for MAF client factory and retry middleware."""
import pytest
from unittest.mock import MagicMock, patch
from skill_gen.utils.maf_client import make_completion_agent
from skill_gen.models.provider import ProviderConfig, LLMProvider


def test_make_completion_agent_raises_without_maf():
    """When MAF is not installed, make_completion_agent should raise RuntimeError."""
    import skill_gen.utils.maf_client as maf_module
    original = maf_module._MAF_AVAILABLE
    try:
        maf_module._MAF_AVAILABLE = False
        with pytest.raises(RuntimeError, match="MAF not installed"):
            make_completion_agent("gpt-4o-mini", "test-agent", "be helpful")
    finally:
        maf_module._MAF_AVAILABLE = original


def test_provider_config_forwarded_to_factory():
    """make_completion_agent passes provider config to create_provider."""
    config = ProviderConfig(provider=LLMProvider.OPENAI, api_key_env="OPENAI_API_KEY")
    with patch("skill_gen.utils.maf_client.create_provider") as mock_create:
        mock_client = MagicMock()
        mock_create.return_value = mock_client
        import skill_gen.utils.maf_client as maf_module
        original = maf_module._MAF_AVAILABLE
        try:
            maf_module._MAF_AVAILABLE = True
            make_completion_agent("gpt-4o", "my-agent", "instructions", provider=config)
            mock_create.assert_called_once_with(config)
        finally:
            maf_module._MAF_AVAILABLE = original
