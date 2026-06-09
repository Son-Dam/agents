"""MAF composer agent stub."""
from __future__ import annotations

from skill_gen.models.agent_contracts import CompositionResult
from skill_gen.models.registry import SkillRegistry
from skill_gen.models.workspace_profile import WorkspaceProfile


async def run_composer_agent(
    registry: SkillRegistry,
    profile: WorkspaceProfile,
    model_id: str = "openai/gpt-4.1",
) -> CompositionResult:
    """Compose workflow skills from validated registry. Stub: returns empty result."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE

        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF composer agent not yet wired")
    except (ImportError, NotImplementedError):
        return CompositionResult()
