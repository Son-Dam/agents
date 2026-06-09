"""MAF client factory with retry middleware (FR-037)."""
from __future__ import annotations
from skill_gen.models.provider import ProviderConfig
from skill_gen.utils.provider_factory import create_provider

try:
    from agent_framework import Agent
    _MAF_AVAILABLE = True
except ImportError:
    Agent = None  # type: ignore[assignment,misc]
    _MAF_AVAILABLE = False


def make_completion_agent(
    model_id: str,
    name: str,
    instructions: str,
    provider: ProviderConfig | None = None,
) -> "Agent":  # type: ignore[type-arg]
    """Create a MAF agent backed by the given model and provider."""
    if not _MAF_AVAILABLE:
        raise RuntimeError("MAF not installed. Install agent-framework to use LLM agents.")

    client = create_provider(provider)
    return client.as_agent(  # type: ignore[attr-defined]
        model=model_id,
        name=name,
        instructions=instructions,
    )
