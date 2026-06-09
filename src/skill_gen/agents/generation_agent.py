"""MAF generation agent — LLM-powered skill generation stub."""
from __future__ import annotations
from skill_gen.models.agent_contracts import GenerationResult
from skill_gen.models.workspace_profile import WorkspaceProfile


async def run_generation_agent(
    profile: WorkspaceProfile,
    model_id: str = "openai/gpt-4.1",
) -> GenerationResult:
    """
    Use LLM to generate skills for the workspace.
    Stub: returns empty result when MAF is not available.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF agent call not yet wired")
    except (ImportError, NotImplementedError):
        return GenerationResult()
