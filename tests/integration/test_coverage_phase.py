"""Integration test for coverage phase."""
import pytest
from pathlib import Path
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.coverage import CoverageGapPriority

FIXTURE_DIR = Path(__file__).parent.parent / "fixtures" / "profiles"


def test_coverage_complete_profile_with_partial_skills():
    """complete.json with 4 scripts, only 2 covered → 2 HIGH gaps."""
    from skill_gen.core.coverage.assessor import assess_coverage
    from skill_gen.models.registry import SkillRegistry, SkillRegistryEntry, AgentFormat
    from skill_gen.models.skill import SkillType
    from datetime import datetime, timezone

    profile = WorkspaceProfile.model_validate_json(
        (FIXTURE_DIR / "complete.json").read_text()
    )

    # Create a registry that covers only 2 of the 4 scripts
    entries = [
        SkillRegistryEntry(name="script-make-test", description="Tests",
                           skill_type=SkillType.SCRIPT_WRAPPER, file_path="/s1/SKILL.md",
                           source_profile_ids=["make-test"]),
        SkillRegistryEntry(name="script-make-deploy", description="Deploy",
                           skill_type=SkillType.SCRIPT_WRAPPER, file_path="/s2/SKILL.md",
                           source_profile_ids=["make-deploy"]),
    ]
    registry = SkillRegistry(
        workspace_root="/tmp", generated_at=datetime.now(timezone.utc),
        agent_format=AgentFormat.VSCODE, skill_count=2, skills=entries,
    )

    report = assess_coverage(profile, registry)

    # 2 of 4 scripts uncovered → 2 HIGH gaps
    high_gaps = [g for g in report.gaps if g.priority == CoverageGapPriority.HIGH]
    assert len(high_gaps) >= 2
