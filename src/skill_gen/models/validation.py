from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    CONFLICT = "conflict"


class ValidationIssueType(str, Enum):
    PATH_NOT_FOUND = "path_not_found"
    # Original names (kept for backward compat)
    REGEX_INVALID = "regex_invalid"
    TABLE_UNKNOWN = "table_unknown"
    TOKEN_UNLINKED = "token_unlinked"
    NAME_DUPLICATE = "name_duplicate"
    # Phase 6 canonical names
    INVALID_REGEX = "invalid_regex"
    SCHEMA_MISMATCH = "schema_mismatch"
    UNRESOLVED_TOKEN = "unresolved_token"
    DUPLICATE_NAME = "duplicate_name"


class ValidationIssue(BaseModel):
    severity: ValidationSeverity
    issue_type: ValidationIssueType
    skill_name: str
    field: str
    message: str
    suggested_fix: str | None = None
    auto_fixed: bool = False


class ValidationResult(BaseModel):
    run_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    skills_checked: int = 0
    issues: list[ValidationIssue] = []
    auto_fixed_count: int = 0
    pass_count: int = 0
    warn_count: int = 0
    error_count: int = 0
    overall: Literal["PASS", "WARN", "FAIL"]
