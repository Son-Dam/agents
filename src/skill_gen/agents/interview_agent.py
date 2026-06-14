"""MAF interview agent — generates gap-specific questions."""
from __future__ import annotations
from skill_gen.models.agent_contracts import InterviewResult
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import WorkspaceGap
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_INSTRUCTIONS = """\
You are a developer workspace assistant resolving configuration gaps.
Given a workspace gap, generate a clear and specific interview question for the developer.

Rules:
- The question_text must directly reference gap.context so the developer knows which file/component is unclear.
- answer_options should be concrete, realistic values (not abstract categories).
- default_answer must be one of the answer_options values, or null if no good default exists.
- skip_if_answered should list gap IDs that this answer would also resolve, if any.

Return structured JSON matching the InterviewResult schema."""


async def run_interview_agent(
    gap: WorkspaceGap,
    model_id: str = "openai/gpt-4o-mini",
    provider: ProviderConfig | None = None,
) -> InterviewResult:
    """
    Generate a targeted question for a workspace gap.
    Falls back to a formatted question from gap fields when MAF is unavailable.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        agent = make_completion_agent(
            model_id=model_id,
            name="InterviewAgent",
            instructions=_INSTRUCTIONS,
            provider=provider,
        )

        candidates_str = ", ".join(gap.candidates) if gap.candidates else "none provided"
        prompt = (
            f"Generate an interview question for the following workspace gap:\n\n"
            f"gap_id: {gap.id}\n"
            f"category: {gap.category.value}\n"
            f"description: {gap.description}\n"
            f"context: {gap.context}\n"
            f"candidates: [{candidates_str}]"
        )

        return await run_structured(agent, prompt, InterviewResult)

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("interview_agent_failed", error=str(e))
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
