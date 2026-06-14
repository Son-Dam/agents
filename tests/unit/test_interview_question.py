"""Tests for interview question generation wiring (D2)."""
from unittest.mock import patch

from skill_gen.cli.interview import _build_question
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import WorkspaceGap, GapCategory


def _gap() -> WorkspaceGap:
    return WorkspaceGap(
        id="gap-1", category=GapCategory.DB_CONNECTION_MISSING,
        description="DB connection missing", context="no conn env var",
        candidates=["DATABASE_URL", "DB_URL"], target_id="db-1",
    )


def test_build_question_falls_back_without_llm():
    """Without credentials, the gap's own fields are used (D2)."""
    with patch("skill_gen.utils.provider_factory.llm_available", return_value=False):
        question, options, default = _build_question(_gap(), ProviderConfig())
    assert question == "DB connection missing"
    assert options == ["DATABASE_URL", "DB_URL"]
    assert default == "DATABASE_URL"


def test_build_question_uses_llm_when_available():
    """With credentials, the LLM agent's question + options are used (D2)."""
    from skill_gen.models.agent_contracts import InterviewResult

    llm_result = InterviewResult(
        gap_id="gap-1",
        question_text="Which env var holds your Postgres connection string?",
        answer_options=["DATABASE_URL", "POSTGRES_DSN"],
        default_answer="DATABASE_URL",
    )

    async def fake_agent(gap, provider=None):
        return llm_result

    with patch("skill_gen.utils.provider_factory.llm_available", return_value=True):
        with patch(
            "skill_gen.agents.interview_agent.run_interview_agent", side_effect=fake_agent
        ):
            question, options, default = _build_question(_gap(), ProviderConfig())

    assert "Postgres" in question
    assert "POSTGRES_DSN" in options
    assert default == "DATABASE_URL"
