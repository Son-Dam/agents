"""MAF investigation agent — LLM supplement to deterministic parsers."""
from __future__ import annotations
from skill_gen.agents.prompts import INVESTIGATION_INSTRUCTIONS, INVESTIGATION_PROMPT_VERSION
from skill_gen.models.agent_contracts import InvestigationResult
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_AGENT_NAME = "InvestigationAgent"
_FALLBACK_MODEL = "openai/gpt-4o-mini"


async def run_investigation_agent(
    profile: WorkspaceProfile,
    model_id: str = "",
    provider: ProviderConfig | None = None,
) -> InvestigationResult:
    """
    Use LLM to supplement deterministic parser output.
    Falls back to empty result when MAF is unavailable.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        _prov = provider or ProviderConfig()
        effective_model = model_id or _prov.resolve_model("investigation", _FALLBACK_MODEL)

        agent = make_completion_agent(
            model_id=effective_model,
            name=_AGENT_NAME,
            instructions=INVESTIGATION_INSTRUCTIONS,
            provider=_prov,
            prompt_version=INVESTIGATION_PROMPT_VERSION,
        )

        profile_summary = profile.model_dump_json(indent=2)
        prompt = (
            "Analyze the following workspace profile and provide supplemental investigation "
            "insights beyond what was deterministically detected.\n\n"
            f"WORKSPACE PROFILE:\n{profile_summary}"
        )

        return await run_structured(
            agent, prompt, InvestigationResult,
            agent_name=_AGENT_NAME,
            model_id=effective_model,
            prompt_version=INVESTIGATION_PROMPT_VERSION,
        )

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("investigation_agent_failed", error=str(e))
        return InvestigationResult()

