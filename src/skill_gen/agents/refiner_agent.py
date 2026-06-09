"""MAF refiner agent stub."""
from __future__ import annotations
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueIssue


async def run_refiner_agent(
    skills: list[SkillFile],
    issues: list[CritiqueIssue],
    model_id: str = "openai/gpt-4o",
) -> list[SkillFile]:
    """Apply fixes to skills. Stub: returns skills unchanged when MAF unavailable."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")
        raise NotImplementedError("MAF refiner agent not yet wired")
    except (ImportError, NotImplementedError):
        return list(skills)
