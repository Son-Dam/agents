"""MAF coverage agent stub."""
from __future__ import annotations
from skill_gen.models.coverage import CoverageReport
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.registry import SkillRegistry


async def run_coverage_agent(
    profile: WorkspaceProfile,
    registry: SkillRegistry,
    model_id: str = "openai/gpt-4.1-nano",
) -> CoverageReport | None:
    """Supplement deterministic coverage with LLM inferred patterns. Stub: returns None."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF coverage agent not yet wired")
    except (ImportError, NotImplementedError):
        return None
