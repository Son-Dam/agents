from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, field_validator


class SkillType(str, Enum):
    LOG_EXTRACTION = "log_extraction"
    DB_QUERY = "db_query"
    CLOUD_LOG = "cloud_log"
    SCRIPT_WRAPPER = "script_wrapper"
    WORKFLOW = "workflow"


class SkillInput(BaseModel):
    name: str
    description: str
    required: bool = True
    example: str | None = None


class SkillOutput(BaseModel):
    name: str
    description: str
    format: str  # "text", "json", "file"


class CredentialRef(BaseModel):
    placeholder: str
    source: str
    required: bool = True


class SkillFile(BaseModel):
    skill_type: SkillType
    name: str
    description: str
    service_name: str | None = None
    inputs: list[SkillInput] = []
    outputs: list[SkillOutput] = []
    triggers: list[str] = []
    commands: list[str]
    credential_refs: list[CredentialRef] = []
    body: str
    source_profile_ids: list[str] = []

    @field_validator("commands")
    @classmethod
    def commands_no_placeholders(cls, v: list[str]) -> list[str]:
        for cmd in v:
            if "{{" in cmd or "}}" in cmd:
                raise ValueError(
                    f"commands must not contain {{{{...}}}} placeholders; "
                    f"found in: {cmd!r}. Use credential_refs instead."
                )
        return v
