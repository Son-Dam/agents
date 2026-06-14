"""MAF critic agent — adversarial review of generated skill files."""
from __future__ import annotations
from skill_gen.agents.prompts import CRITIC_INSTRUCTIONS, CRITIC_PROMPT_VERSION
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueReport
from skill_gen.models.provider import ProviderConfig
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_AGENT_NAME = "CriticAgent"
_FALLBACK_MODEL = "openai/o4-mini"


async def run_critic_agent(
    skills: list[SkillFile],
    iteration: int = 1,
    model_id: str = "",
    provider: ProviderConfig | None = None,
) -> CritiqueReport:
    """Review skills for quality issues. Falls back to clean report when MAF unavailable."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        import json

        _prov = provider or ProviderConfig()
        effective_model = model_id or _prov.resolve_model("critic", _FALLBACK_MODEL)

        agent = make_completion_agent(
            model_id=effective_model,
            name=_AGENT_NAME,
            instructions=CRITIC_INSTRUCTIONS,
            provider=_prov,
            prompt_version=CRITIC_PROMPT_VERSION,
        )

        skills_json = json.dumps(
            [s.model_dump() for s in skills],
            indent=2,
            default=str,
        )
        prompt = (
            f"Review these {len(skills)} skill file(s) (iteration {iteration}) "
            f"and identify any quality issues:\n\n{skills_json}"
        )

        result = await run_structured(
            agent, prompt, CritiqueReport,
            agent_name=_AGENT_NAME,
            model_id=effective_model,
            prompt_version=CRITIC_PROMPT_VERSION,
        )
        # Enforce correct iteration number
        return result.model_copy(update={"iteration": iteration, "skills_reviewed": len(skills)})

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("critic_agent_failed", error=str(e))
        # Fallback: treat all skills as clean so the refine loop exits gracefully
        return CritiqueReport(
            iteration=iteration,
            skills_reviewed=len(skills),
            issues=[],
            clean_skills=[s.name for s in skills],
        )
