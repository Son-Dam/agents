"""MAF coverage agent — LLM-inferred coverage gap analysis."""
from __future__ import annotations
from skill_gen.agents.prompts import COVERAGE_INSTRUCTIONS, COVERAGE_PROMPT_VERSION
from skill_gen.models.coverage import CoverageReport
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.registry import SkillRegistry
from skill_gen.models.provider import ProviderConfig
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_AGENT_NAME = "CoverageAgent"
_FALLBACK_MODEL = "openai/gpt-4.1-nano"


async def run_coverage_agent(
    profile: WorkspaceProfile,
    registry: SkillRegistry,
    model_id: str = "",
    provider: ProviderConfig | None = None,
) -> CoverageReport | None:
    """Supplement deterministic coverage with LLM-inferred patterns. Returns None on failure."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        import json

        _prov = provider or ProviderConfig()
        effective_model = model_id or _prov.resolve_model("coverage", _FALLBACK_MODEL)

        agent = make_completion_agent(
            model_id=effective_model,
            name=_AGENT_NAME,
            instructions=COVERAGE_INSTRUCTIONS,
            provider=_prov,
            prompt_version=COVERAGE_PROMPT_VERSION,
        )

        payload = {
            "workspace_profile": json.loads(profile.model_dump_json()),
            "skill_registry": json.loads(registry.model_dump_json()),
        }
        prompt = (
            "Identify coverage gaps in the skill registry relative to the workspace profile.\n\n"
            + json.dumps(payload, indent=2, default=str)
        )

        return await run_structured(
            agent, prompt, CoverageReport,
            agent_name=_AGENT_NAME,
            model_id=effective_model,
            prompt_version=COVERAGE_PROMPT_VERSION,
        )

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("coverage_agent_failed", error=str(e))
        return None
