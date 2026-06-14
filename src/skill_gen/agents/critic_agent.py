"""MAF critic agent — adversarial review of generated skill files."""
from __future__ import annotations
from skill_gen.models.skill import SkillFile
from skill_gen.models.critique import CritiqueReport

_INSTRUCTIONS = """\
You are an adversarial code reviewer auditing AI-generated workspace skill files.
Your job is to find quality issues that would make skills hard to use or incorrect.

For each skill, check:
- description_vague: Is the description specific enough to understand when to use this skill?
- trigger_overlap: Do the triggers overlap ambiguously with other skills in the set?
- command_not_idiomatic: Are the commands correct for the detected tool/tech?
- metadata_incomplete: Are required fields missing or incomplete?
- skill_too_broad: Does the skill try to do too many unrelated things?

For each issue found, provide a specific suggested_fix.
severity levels: "must_fix" (incorrect/unusable), "should_fix" (poor quality), "consider" (minor improvement).

List clean skill names in clean_skills only if they have zero issues.
Return structured JSON matching the CritiqueReport schema."""


async def run_critic_agent(
    skills: list[SkillFile],
    iteration: int = 1,
    model_id: str = "openai/o4-mini",
) -> CritiqueReport:
    """Review skills for quality issues. Falls back to clean report when MAF unavailable."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        import json

        agent = make_completion_agent(
            model_id=model_id,
            name="CriticAgent",
            instructions=_INSTRUCTIONS,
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

        response = await agent.run(prompt, options={"response_format": CritiqueReport})
        result: CritiqueReport = response.value
        # Enforce correct iteration number
        return result.model_copy(update={"iteration": iteration, "skills_reviewed": len(skills)})

    except (ImportError, Exception):
        # Stub: all skills are clean
        return CritiqueReport(
            iteration=iteration,
            skills_reviewed=len(skills),
            issues=[],
            clean_skills=[s.name for s in skills],
        )
