"""Tests for MAF client factory and retry middleware."""
import pytest
from unittest.mock import MagicMock, patch
from skill_gen.utils.maf_client import make_completion_agent, run_structured, StructuredOutputParseError
from skill_gen.models.provider import ProviderConfig, LLMProvider
from skill_gen.models.agent_contracts import InvestigationResult


class _FakeHTTPError(Exception):
    """Mimics an OpenAI SDK error exposing status_code / response.headers."""

    def __init__(self, status_code: int, retry_after: str | None = None):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code
        if retry_after is not None:
            self.response = type("R", (), {"headers": {"retry-after": retry_after}})()


class _FakeResponse:
    def __init__(self, value, text: str = ""):
        self.value = value
        self.text = text


class _FakeAgent:
    """Pops one behavior per run() call; an Exception is raised, else returned."""

    def __init__(self, behaviors):
        self._behaviors = list(behaviors)
        self.calls = 0

    async def run(self, prompt, options=None):
        self.calls += 1
        behavior = self._behaviors.pop(0)
        if isinstance(behavior, Exception):
            raise behavior
        return behavior


@pytest.mark.asyncio
async def test_run_structured_retries_5xx_then_succeeds():
    """HTTP 5xx errors are retried with exponential backoff (FR-037)."""
    ok = _FakeResponse(InvestigationResult(tech_stack_notes=["x"]))
    agent = _FakeAgent([_FakeHTTPError(503), _FakeHTTPError(500), ok])
    delays: list[float] = []

    async def fake_sleep(d):
        delays.append(d)

    result = await run_structured(agent, "p", InvestigationResult, sleep=fake_sleep)
    assert isinstance(result, InvestigationResult)
    assert agent.calls == 3
    assert delays == [1.0, 2.0]  # 2**0, 2**1


@pytest.mark.asyncio
async def test_run_structured_429_respects_retry_after():
    """HTTP 429 honors the Retry-After header for the backoff delay (FR-037)."""
    ok = _FakeResponse(InvestigationResult())
    agent = _FakeAgent([_FakeHTTPError(429, retry_after="7"), ok])
    delays: list[float] = []

    async def fake_sleep(d):
        delays.append(d)

    await run_structured(agent, "p", InvestigationResult, sleep=fake_sleep)
    assert delays == [7.0]


@pytest.mark.asyncio
async def test_run_structured_parse_failure_raises_after_retries():
    """A None value is retried 3× then raises STRUCTURED_OUTPUT_PARSE_FAILURE (FR-037)."""
    agent = _FakeAgent([_FakeResponse(None, text="garbage")] * 4)
    delays: list[float] = []

    async def fake_sleep(d):
        delays.append(d)

    with pytest.raises(StructuredOutputParseError, match="STRUCTURED_OUTPUT_PARSE_FAILURE"):
        await run_structured(agent, "p", InvestigationResult, sleep=fake_sleep)
    assert agent.calls == 4  # initial + 3 retries
    assert delays == [1.0, 2.0, 4.0]


@pytest.mark.asyncio
async def test_run_structured_transient_exhausted_reraises_original():
    """When 5xx never recovers, the original error (not a parse error) is raised."""
    agent = _FakeAgent([_FakeHTTPError(500)] * 4)

    async def fake_sleep(d):
        pass

    with pytest.raises(_FakeHTTPError) as exc_info:
        await run_structured(agent, "p", InvestigationResult, sleep=fake_sleep)
    assert exc_info.value.status_code == 500
    assert agent.calls == 4


@pytest.mark.asyncio
async def test_run_structured_non_retryable_raises_immediately():
    """A 4xx (non-429) error is not retried."""
    agent = _FakeAgent([_FakeHTTPError(400)])

    async def fake_sleep(d):
        pass

    with pytest.raises(_FakeHTTPError):
        await run_structured(agent, "p", InvestigationResult, sleep=fake_sleep)
    assert agent.calls == 1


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
    """make_completion_agent passes provider config and model to create_provider."""
    config = ProviderConfig(provider=LLMProvider.OPENAI, api_key_env="OPENAI_API_KEY")
    with patch("skill_gen.utils.maf_client.create_provider") as mock_create:
        mock_client = MagicMock()
        mock_create.return_value = mock_client
        import skill_gen.utils.maf_client as maf_module
        original = maf_module._MAF_AVAILABLE
        try:
            maf_module._MAF_AVAILABLE = True
            make_completion_agent("gpt-4o", "my-agent", "instructions", provider=config)
            mock_create.assert_called_once_with(config, model="gpt-4o")
            # as_agent must be called WITHOUT a model kwarg (MAF as_agent has no model param)
            mock_client.as_agent.assert_called_once_with(
                name="my-agent", instructions="instructions"
            )
        finally:
            maf_module._MAF_AVAILABLE = original


def test_make_completion_agent_builds_real_agent():
    """With MAF installed, the corrected construction path yields a usable agent."""
    pytest.importorskip("agent_framework.openai")
    import os
    from unittest.mock import patch as _patch

    with _patch.dict(os.environ, {"GITHUB_API_KEY": "dummy-token"}):
        agent = make_completion_agent(
            "openai/gpt-4o-mini", "InvestigationAgent", "be helpful"
        )
    assert agent.name == "InvestigationAgent"
    # The agent must expose an async run() method for structured-output calls.
    assert hasattr(agent, "run")
