"""MAF interview agent — generates gap-specific questions."""
from __future__ import annotations
from skill_gen.agents.prompts import INTERVIEW_INSTRUCTIONS, INTERVIEW_PROMPT_VERSION
from skill_gen.models.agent_contracts import InterviewResult
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import WorkspaceGap
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_AGENT_NAME = "InterviewAgent"
_FALLBACK_MODEL = "openai/gpt-4o-mini"


async def run_interview_agent(
    gap: WorkspaceGap,
    model_id: str = "",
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

        _prov = provider or ProviderConfig()
        effective_model = model_id or _prov.resolve_model("interview", _FALLBACK_MODEL)

        agent = make_completion_agent(
            model_id=effective_model,
            name=_AGENT_NAME,
            instructions=INTERVIEW_INSTRUCTIONS,
            provider=_prov,
            prompt_version=INTERVIEW_PROMPT_VERSION,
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

        return await run_structured(
            agent, prompt, InterviewResult,
            agent_name=_AGENT_NAME,
            model_id=effective_model,
            prompt_version=INTERVIEW_PROMPT_VERSION,
        )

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

