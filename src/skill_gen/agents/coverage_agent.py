"""MAF coverage agent — LLM-inferred coverage gap analysis."""
from __future__ import annotations
from skill_gen.models.coverage import CoverageReport
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.registry import SkillRegistry
from skill_gen.models.provider import ProviderConfig
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_INSTRUCTIONS = """\
You are a developer experience engineer assessing skill coverage for a workspace.
You receive a workspace profile (what exists) and a skill registry (what has been generated).

Identify coverage gaps the deterministic assessor may have missed — for example:
- Implicit workflows that span multiple services
- Environment-specific operational tasks (local vs CI vs production)
- Developer convenience scripts not captured by file parsers
- Observability patterns (health checks, metrics queries) not explicitly scripted

For each gap found, provide:
- id: unique string (e.g. "cov-gap-llm-001")
- description: one sentence describing what capability is missing
- priority: "high" | "medium" | "low"
- evidence: list of strings explaining why this gap exists
- suggested_skill_name: kebab-case name for the skill that would fill the gap
- auto_generated: true if you're generating a draft skill, false otherwise

Also provide summary statistics matching the profile.
Return structured JSON matching the CoverageReport schema."""


async def run_coverage_agent(
    profile: WorkspaceProfile,
    registry: SkillRegistry,
    model_id: str = "openai/gpt-4.1-nano",
    provider: ProviderConfig | None = None,
) -> CoverageReport | None:
    """Supplement deterministic coverage with LLM-inferred patterns. Returns None on failure."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        import json

        agent = make_completion_agent(
            model_id=model_id,
            name="CoverageAgent",
            instructions=_INSTRUCTIONS,
            provider=provider,
        )

        payload = {
            "workspace_profile": json.loads(profile.model_dump_json()),
            "skill_registry": json.loads(registry.model_dump_json()),
        }
        prompt = (
            "Identify coverage gaps in the skill registry relative to the workspace profile.\n\n"
            + json.dumps(payload, indent=2, default=str)
        )

        return await run_structured(agent, prompt, CoverageReport)

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("coverage_agent_failed", error=str(e))
        return None
