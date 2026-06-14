"""MAF composer agent — synthesises multi-step workflow skills from the registry."""
from __future__ import annotations
from pydantic import BaseModel
from skill_gen.agents.prompts import COMPOSER_INSTRUCTIONS, COMPOSER_PROMPT_VERSION
from skill_gen.models.agent_contracts import CompositionResult
from skill_gen.models.registry import SkillRegistry
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.models.provider import ProviderConfig
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_AGENT_NAME = "ComposerAgent"
_FALLBACK_MODEL = "openai/gpt-4.1"


class _RawWorkflowOutput(BaseModel):
    """Safe intermediate model before SkillFile validation."""
    skill_type: str = "workflow"
    name: str
    description: str
    service_name: str | None = None
    triggers: list[str] = []
    commands: list[str]
    body: str
    source_profile_ids: list[str] = []
    inputs: list[dict] = []
    outputs: list[dict] = []
    credential_refs: list[dict] = []


class _RawCompositionResult(BaseModel):
    workflows: list[_RawWorkflowOutput] = []
    skipped_patterns: list[str] = []
    composition_notes: list[str] = []


async def run_composer_agent(
    registry: SkillRegistry,
    profile: WorkspaceProfile,
    model_id: str = "",
    provider: ProviderConfig | None = None,
) -> CompositionResult:
    """Compose workflow skills from validated registry. Falls back to empty result."""
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        import json
        from skill_gen.models.skill import SkillFile, SkillType, SkillInput, SkillOutput, CredentialRef

        _prov = provider or ProviderConfig()
        effective_model = model_id or _prov.resolve_model("composer", _FALLBACK_MODEL)

        agent = make_completion_agent(
            model_id=effective_model,
            name=_AGENT_NAME,
            instructions=COMPOSER_INSTRUCTIONS,
            provider=_prov,
            prompt_version=COMPOSER_PROMPT_VERSION,
        )

        payload = {
            "skill_registry": json.loads(registry.model_dump_json()),
            "workspace_summary": {
                "tech_stack": json.loads(profile.tech_stack.model_dump_json()),
                "services": [s.name for s in profile.services],
                "script_count": len(profile.existing_scripts),
            },
        }
        prompt = (
            "Compose workflow skills from this validated skill registry.\n\n"
            + json.dumps(payload, indent=2, default=str)
        )

        raw = await run_structured(
            agent, prompt, _RawCompositionResult,
            agent_name=_AGENT_NAME,
            model_id=effective_model,
            prompt_version=COMPOSER_PROMPT_VERSION,
        )

        valid_workflows: list[SkillFile] = []
        skipped = list(raw.skipped_patterns)
        for wf in raw.workflows:
            try:
                skill = SkillFile(
                    skill_type=SkillType(wf.skill_type),
                    name=wf.name,
                    description=wf.description,
                    service_name=wf.service_name,
                    triggers=wf.triggers,
                    commands=wf.commands,
                    body=wf.body,
                    source_profile_ids=wf.source_profile_ids,
                    inputs=[SkillInput(**i) for i in wf.inputs],
                    outputs=[SkillOutput(**o) for o in wf.outputs],
                    credential_refs=[CredentialRef(**c) for c in wf.credential_refs],
                )
                valid_workflows.append(skill)
            except Exception:
                skipped.append(wf.name)

        return CompositionResult(
            workflows=valid_workflows,
            skipped_patterns=skipped,
            composition_notes=raw.composition_notes,
        )

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("composer_agent_failed", error=str(e))
        return CompositionResult()
