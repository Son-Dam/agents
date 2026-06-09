"""MAF interview agent — generates gap-specific questions."""
from __future__ import annotations
from skill_gen.models.agent_contracts import InterviewResult
from skill_gen.models.workspace_profile import WorkspaceGap


async def run_interview_agent(
    gap: WorkspaceGap,
    model_id: str = "openai/gpt-4o-mini",
) -> InterviewResult:
    """
    Generate a targeted question for a workspace gap.
    Stub: returns a formatted question from gap.context when MAF is unavailable.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF agent call not yet wired")
    except (ImportError, NotImplementedError):
        candidates = gap.candidates or []
        return InterviewResult(
            gap_id=gap.id,
            question_text=(
                f"{gap.description}\n"
                f"Context: {gap.context}"
            ),
            answer_options=candidates,
            default_answer=candidates[0] if candidates else None,
        )
