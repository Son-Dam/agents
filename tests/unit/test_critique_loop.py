"""Tests for critique_loop orchestrator."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from skill_gen.models.skill import SkillFile, SkillType
from skill_gen.models.critique import CritiqueReport, CritiqueIssue, CritiqueIssueType, RefinementHistory


def _make_skill(name: str = "test-skill", desc: str = "A test skill") -> SkillFile:
    return SkillFile(
        skill_type=SkillType.SCRIPT_WRAPPER, name=name, description=desc,
        commands=["echo hello"], body=f"# {name}\n```bash\necho hello\n```",
    )


class TestCritiqueLoop:
    @pytest.mark.asyncio
    async def test_early_exit_when_all_clean(self, monkeypatch):
        """Loop exits after iteration 1 if all skills are clean."""
        from skill_gen.core.refinement import critique_loop

        clean_report = CritiqueReport(iteration=1, skills_reviewed=2,
                                       issues=[], clean_skills=["s1", "s2"])

        mock_critic = AsyncMock(return_value=clean_report)
        monkeypatch.setattr(critique_loop, "_call_critic_agent", mock_critic)
        monkeypatch.setattr(critique_loop, "_call_refiner_agent", AsyncMock(return_value=[]))

        skills = [_make_skill("s1"), _make_skill("s2")]
        history, final_skills = await critique_loop.run_critique_loop(skills, max_iterations=2)

        assert mock_critic.call_count == 1  # early exit after 1st iteration

    @pytest.mark.asyncio
    async def test_provider_threaded_to_agents(self, monkeypatch):
        """run_critique_loop forwards the ProviderConfig to critic and refiner (B2)."""
        from skill_gen.core.refinement import critique_loop
        from skill_gen.models.provider import ProviderConfig, LLMProvider

        issue = CritiqueIssue(skill_name="s1", issue_type=CritiqueIssueType.DESCRIPTION_VAGUE,
                              description="Vague", suggested_fix="Be specific", severity="must_fix")
        report = CritiqueReport(iteration=1, skills_reviewed=1, issues=[issue], clean_skills=[])

        mock_critic = AsyncMock(return_value=report)
        mock_refiner = AsyncMock(return_value=[_make_skill("s1")])
        monkeypatch.setattr(critique_loop, "_call_critic_agent", mock_critic)
        monkeypatch.setattr(critique_loop, "_call_refiner_agent", mock_refiner)

        provider = ProviderConfig(provider=LLMProvider.OPENAI)
        await critique_loop.run_critique_loop(
            [_make_skill("s1")], max_iterations=1, provider=provider
        )

        # Provider must be passed positionally to both agent calls.
        assert mock_critic.call_args.args[-1] is provider
        assert mock_refiner.call_args.args[-1] is provider

    @pytest.mark.asyncio
    async def test_max_iterations_respected(self, monkeypatch):
        """Loop does not exceed max_iterations."""
        from skill_gen.core.refinement import critique_loop

        issue = CritiqueIssue(skill_name="s1", issue_type=CritiqueIssueType.DESCRIPTION_VAGUE,
                               description="Vague", suggested_fix="Be specific", severity="must_fix")
        report_with_issues = CritiqueReport(iteration=1, skills_reviewed=1,
                                             issues=[issue], clean_skills=[])

        mock_critic = AsyncMock(return_value=report_with_issues)
        monkeypatch.setattr(critique_loop, "_call_critic_agent", mock_critic)
        monkeypatch.setattr(critique_loop, "_call_refiner_agent", AsyncMock(return_value=[]))

        skills = [_make_skill("s1")]
        history, final_skills = await critique_loop.run_critique_loop(skills, max_iterations=2)

        assert mock_critic.call_count <= 2

    @pytest.mark.asyncio
    async def test_refinement_history_records_changes(self, monkeypatch):
        """RefinementHistory is populated for skills with changes."""
        from skill_gen.core.refinement import critique_loop
        from skill_gen.models.critique import FieldChange

        issue = CritiqueIssue(skill_name="s1", issue_type=CritiqueIssueType.DESCRIPTION_VAGUE,
                               description="Vague", suggested_fix="Be specific", severity="must_fix")
        first_report = CritiqueReport(iteration=1, skills_reviewed=1,
                                       issues=[issue], clean_skills=[])
        second_report = CritiqueReport(iteration=2, skills_reviewed=1,
                                        issues=[], clean_skills=["s1"])

        call_count = {"n": 0}
        async def mock_critic(*args, **kwargs):
            call_count["n"] += 1
            return first_report if call_count["n"] == 1 else second_report

        refined_skill = _make_skill("s1", desc="A very specific test skill that runs pytest")
        async def mock_refiner(skills, issues, provider=None):
            return [refined_skill]

        monkeypatch.setattr(critique_loop, "_call_critic_agent", mock_critic)
        monkeypatch.setattr(critique_loop, "_call_refiner_agent", mock_refiner)

        skills = [_make_skill("s1")]
        history, final_skills = await critique_loop.run_critique_loop(skills, max_iterations=2)

        assert len(history) >= 1
        assert history[0].skill_name == "s1"
