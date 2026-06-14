"""MAF generation agent — LLM-powered supplemental skill generation."""
from __future__ import annotations
from pydantic import BaseModel
from skill_gen.models.agent_contracts import GenerationResult
from skill_gen.models.provider import ProviderConfig
from skill_gen.models.workspace_profile import WorkspaceProfile
from skill_gen.utils.logging import get_logger

logger = get_logger(__name__)

_INSTRUCTIONS = """\
You are an expert DevOps/platform engineer generating workspace skill files.
Analyze the workspace profile and generate SkillFile entries for capabilities the deterministic
rules may have missed (e.g. unusual toolchains, project-specific scripts, monorepo patterns).

CRITICAL RULES:
1. commands must use POSIX-style shell variable syntax (e.g. $DATABASE_URL, $REDIS_URL).
   NEVER use template placeholders with double curly braces.
2. Each skill must have at least one concrete, runnable command.
3. skill_type must be one of: log_extraction | db_query | cloud_log | script_wrapper | workflow
4. body must contain a short markdown description and at least one fenced code block.
5. Only generate skills for capabilities clearly evidenced in the profile — no speculation.

Return structured JSON matching the GenerationResult schema.
If no additional skills are warranted, return an empty skills list with a note."""

# Intermediate model without the commands validator — lets us parse safely
class _RawSkillInput(BaseModel):
    skill_type: str
    name: str
    description: str
    service_name: str | None = None
    inputs: list[dict] = []
    outputs: list[dict] = []
    triggers: list[str] = []
    commands: list[str]
    credential_refs: list[dict] = []
    body: str
    source_profile_ids: list[str] = []


class _RawGenerationResult(BaseModel):
    skills: list[_RawSkillInput] = []
    skipped_capabilities: list[str] = []
    generation_notes: list[str] = []


async def run_generation_agent(
    profile: WorkspaceProfile,
    model_id: str = "openai/gpt-4.1",
    provider: ProviderConfig | None = None,
) -> GenerationResult:
    """
    Use LLM to generate skills for the workspace.
    Falls back to empty result when MAF is not available.
    """
    try:
        from skill_gen.utils.maf_client import _MAF_AVAILABLE, make_completion_agent, run_structured
        if not _MAF_AVAILABLE:
            raise ImportError("MAF not available")

        from skill_gen.models.skill import SkillFile, SkillType, SkillInput, SkillOutput, CredentialRef

        agent = make_completion_agent(
            model_id=model_id,
            name="GenerationAgent",
            instructions=_INSTRUCTIONS,
            provider=provider,
        )

        profile_json = profile.model_dump_json(indent=2)
        prompt = (
            "Generate additional workspace skill files for any capabilities the deterministic "
            "rules may have missed. Only generate skills with clear evidence in the profile.\n\n"
            f"WORKSPACE PROFILE:\n{profile_json}"
        )

        raw = await run_structured(agent, prompt, _RawGenerationResult)

        # Convert raw output to validated SkillFile objects, skipping any with invalid commands
        valid_skills: list[SkillFile] = []
        skipped = list(raw.skipped_capabilities)
        for raw_skill in raw.skills:
            try:
                skill = SkillFile(
                    skill_type=SkillType(raw_skill.skill_type),
                    name=raw_skill.name,
                    description=raw_skill.description,
                    service_name=raw_skill.service_name,
                    triggers=raw_skill.triggers,
                    commands=raw_skill.commands,
                    body=raw_skill.body,
                    source_profile_ids=raw_skill.source_profile_ids,
                    inputs=[SkillInput(**i) for i in raw_skill.inputs],
                    outputs=[SkillOutput(**o) for o in raw_skill.outputs],
                    credential_refs=[CredentialRef(**c) for c in raw_skill.credential_refs],
                )
                valid_skills.append(skill)
            except Exception:
                skipped.append(raw_skill.name)

        return GenerationResult(
            skills=valid_skills,
            skipped_capabilities=skipped,
            generation_notes=raw.generation_notes,
        )

    except Exception as e:
        if not isinstance(e, ImportError):
            logger.warning("generation_agent_failed", error=str(e))
        return GenerationResult()
