"""MAF investigation agent — LLM supplement to deterministic parsers."""
from __future__ import annotations
from skill_gen.models.agent_contracts import InvestigationResult
from skill_gen.models.workspace_profile import WorkspaceProfile


async def run_investigation_agent(
    profile: WorkspaceProfile,
    model_id: str = "openai/gpt-4o-mini",
) -> InvestigationResult:
    """
    Use LLM to supplement deterministic parser output.
    Stub: returns empty result when MAF is not available.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF agent call not yet wired")
    except (ImportError, NotImplementedError):
        return InvestigationResult()
