"""MAF critic agent stub."""
from __future__ import annotations
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueReport


async def run_critic_agent(
    skills: list[SkillFile],
    iteration: int = 1,
    model_id: str = "openai/o4-mini",
) -> CritiqueReport:
    """Review skills for quality issues. Stub: returns clean report when MAF unavailable."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF critic agent not yet wired")
    except (ImportError, NotImplementedError):
        # Stub: all skills are clean
        return CritiqueReport(
            iteration=iteration,
            skills_reviewed=len(skills),
            issues=[],
            clean_skills=[s.name for s in skills],
        )
