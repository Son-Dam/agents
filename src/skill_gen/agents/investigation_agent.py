"""MAF investigation agent — LLM supplement to deterministic parsers."""
from __future__ import annotations
from skill_gen.models.agent_contracts import InvestigationResult
from skill_gen.models.workspace_profile import WorkspaceProfile

_INSTRUCTIONS = """\
You are an expert software architect performing static analysis of a workspace profile.
Your job is to infer insights that deterministic file-scanning tools may have missed.

Return structured JSON with:
- inferred_service_boundaries: list of service boundary names you can deduce from the data
- inferred_script_purposes: map of script id → one-sentence purpose description
- tech_stack_notes: list of architectural observations (e.g. microservices, monorepo, event-driven)
- confidence_overrides: map of component id → adjusted confidence float (0.0–1.0)

Be concise and evidence-based. Only report inferences supported by the data provided."""


async def run_investigation_agent(
    profile: WorkspaceProfile,
    model_id: str = "openai/gpt-4o-mini",
) -> InvestigationResult:
    """
    Use LLM to supplement deterministic parser output.
    Falls back to empty result when MAF is unavailable.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        agent = make_completion_agent(
            model_id=model_id,
            name="InvestigationAgent",
            instructions=_INSTRUCTIONS,
        )

        profile_summary = profile.model_dump_json(indent=2)
        prompt = (
            "Analyze the following workspace profile and provide supplemental investigation "
            "insights beyond what was deterministically detected.\n\n"
            f"WORKSPACE PROFILE:\n{profile_summary}"
        )

        response = await agent.run(prompt, options={"response_format": InvestigationResult})
        return response.value

    except (ImportError, Exception):
        return InvestigationResult()
