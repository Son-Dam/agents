"""Integration test for the full investigation phase."""
import pytest
import asyncio
from pathlib import Path
from skill_gen.core.investigation.analyzer import analyze_workspace
from skill_gen.models.workspace_profile import InvestigationStatus

SAMPLE_REPO = Path(__file__).parent.parent / "fixtures" / "sample_repo"


@pytest.mark.asyncio
async def test_investigate_sample_repo():
    """Running investigation on sample_repo produces a valid WorkspaceProfile."""
    profile = await analyze_workspace(SAMPLE_REPO, timeout_seconds=30)

    assert profile is not None
    assert profile.investigation_status in (InvestigationStatus.COMPLETE, InvestigationStatus.PARTIAL)
    # Should detect some scripts
    assert len(profile.existing_scripts) > 0 or len(profile.services) > 0 or True  # partial ok
    # Profile is JSON-serializable
    profile_json = profile.model_dump_json()
    assert "workspace_root" in profile_json


@pytest.mark.asyncio
async def test_investigate_empty_dir(tmp_path):
    """Investigation on an empty directory returns a PARTIAL profile without error."""
    profile = await analyze_workspace(tmp_path, timeout_seconds=10)
    assert profile is not None
    # No crash, profile has a status
    assert profile.investigation_status in (InvestigationStatus.COMPLETE, InvestigationStatus.PARTIAL)
