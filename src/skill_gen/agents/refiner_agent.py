"""MAF refiner agent — applies targeted fixes based on critic issues."""
from __future__ import annotations
from pydantic import BaseModel
from skill_gen.agents.prompts import REFINER_INSTRUCTIONS, REFINER_PROMPT_VERSION
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueIssue
from skill_gen.models.provider import ProviderConfig
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_AGENT_NAME = "RefinerAgent"
_FALLBACK_MODEL = "openai/gpt-4o"


class _RefinedOutput(BaseModel):
    """Wrapper for structured output — list of refined skill raw dicts."""
    refined_skills: list[dict] = []
    refinement_notes: list[str] = []


async def run_refiner_agent(
    skills: list[SkillFile],
    issues: list[CritiqueIssue],
    model_id: str = "",
    provider: ProviderConfig | None = None,
) -> list[SkillFile]:
    """Apply fixes to skills. Falls back to skills unchanged when MAF unavailable."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        import json

        _prov = provider or ProviderConfig()
        effective_model = model_id or _prov.resolve_model("refiner", _FALLBACK_MODEL)

        # Only include skills that actually have issues
        affected_names = {iss.skill_name for iss in issues}
        skills_to_refine = [s for s in skills if s.name in affected_names]
        unaffected = [s for s in skills if s.name not in affected_names]

        if not skills_to_refine:
            return list(skills)

        agent = make_completion_agent(
            model_id=effective_model,
            name=_AGENT_NAME,
            instructions=REFINER_INSTRUCTIONS,
            provider=_prov,
            prompt_version=REFINER_PROMPT_VERSION,
        )

        payload = {
            "skills": [s.model_dump() for s in skills_to_refine],
            "issues": [iss.model_dump() for iss in issues],
        }
        prompt = (
            "Apply the critique issues to improve the following skill files:\n\n"
            + json.dumps(payload, indent=2, default=str)
        )

        raw = await run_structured(
            agent, prompt, _RefinedOutput,
            agent_name=_AGENT_NAME,
            model_id=effective_model,
            prompt_version=REFINER_PROMPT_VERSION,
        )

        # Rebuild SkillFile objects; fall back to original for any invalid output
        refined_by_name: dict[str, SkillFile] = {}
        for raw_skill in raw.refined_skills:
            try:
                skill = SkillFile.model_validate(raw_skill)
                refined_by_name[skill.name] = skill
            except Exception:
                pass  # Keep original if validation fails

        # Merge: refined (where successful) + unaffected
        result: list[SkillFile] = []
        for skill in skills_to_refine:
            result.append(refined_by_name.get(skill.name, skill))
        result.extend(unaffected)
        return result

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("refiner_agent_failed", error=str(e))
        return list(skills)
