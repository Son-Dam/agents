"""Integration test for refine phase."""
import pytest
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.critique import CritiqueIssueType


@pytest.mark.asyncio
async def test_refine_phase_with_stubs():
    """Run full refinement loop with stub agents — verifies structure."""
    from skill_gen.core.refinement.critique_loop import run_critique_loop

    skills = [
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="vague-skill",
                   description="does stuff",  # deliberately vague
                   commands=["./mystery.sh"], body="# Vague\n```bash\n./mystery.sh\n```"),
        SkillFile(skill_type=SkillType.SCRIPT_WRAPPER, name="good-skill",
                   description="Run pytest tests with full coverage reporting",
                   commands=["pytest tests/ --cov=src"],
                   body="# Tests\n```bash\npytest tests/ --cov=src\n```"),
    ]

    history, final_skills = await run_critique_loop(skills, max_iterations=2)

    # With stub agents: all skills emerge as "clean" → 1 iteration, no changes
    assert len(final_skills) == 2
    assert isinstance(history, list)
