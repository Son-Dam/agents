"""Tests for agent error handling (#14): real LLM failures must be logged,
not silently swallowed, while a graceful fallback is still returned.
ImportError (MAF absent) must stay silent."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest

from skill_gen.models.workspace_profile import (
    WorkspaceProfile,
    TechStack,
    InvestigationStatus,
)


def _profile() -> WorkspaceProfile:
    now = datetime.now(timezone.utc)
    return WorkspaceProfile(
        generated_at=now,
        last_updated_at=now,
        workspace_root="/tmp/test",
        tech_stack=TechStack(detection_confidence=0.9),
        investigation_status=InvestigationStatus.COMPLETE,
    )


@pytest.mark.asyncio
async def test_runtime_failure_is_logged_and_falls_back():
    """A non-ImportError failure is logged via structlog and returns a fallback."""
    import skill_gen.utils.maf_client as maf_module
    from skill_gen.agents import investigation_agent
    from skill_gen.models.agent_contracts import InvestigationResult

    original = maf_module._MAF_AVAILABLE
    try:
        maf_module._MAF_AVAILABLE = True
        with patch.object(
            maf_module, "make_completion_agent", side_effect=RuntimeError("boom")
        ):
            with patch.object(investigation_agent.logger, "warning") as mock_warn:
                result = await investigation_agent.run_investigation_agent(_profile())

        assert isinstance(result, InvestigationResult)  # graceful fallback
        mock_warn.assert_called_once()
        # The failure reason must be captured for observability.
        assert "boom" in str(mock_warn.call_args)
    finally:
        maf_module._MAF_AVAILABLE = original


@pytest.mark.asyncio
async def test_import_error_is_silent():
    """When MAF is unavailable, the fallback is returned WITHOUT a warning log."""
    import skill_gen.utils.maf_client as maf_module
    from skill_gen.agents import investigation_agent
    from skill_gen.models.agent_contracts import InvestigationResult

    original = maf_module._MAF_AVAILABLE
    try:
        maf_module._MAF_AVAILABLE = False  # forces ImportError path
        with patch.object(investigation_agent.logger, "warning") as mock_warn:
            result = await investigation_agent.run_investigation_agent(_profile())

        assert isinstance(result, InvestigationResult)
        mock_warn.assert_not_called()
    finally:
        maf_module._MAF_AVAILABLE = original
