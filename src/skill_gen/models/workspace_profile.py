from __future__ import annotations
from datetime import datetime
from enum import Enum
from pathlib import Path
from pydantic import BaseModel


class InvestigationStatus(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"


class GapCategory(str, Enum):
    LOG_PATH_AMBIGUOUS = "log_path_ambiguous"
    DB_CONNECTION_MISSING = "db_connection_missing"
    CLOUD_PROJECT_UNKNOWN = "cloud_project_unknown"
    SCRIPT_PURPOSE_UNCLEAR = "script_purpose_unclear"
    TECH_STACK_UNCERTAIN = "tech_stack_uncertain"
    SERVICE_BOUNDARY_AMBIGUOUS = "service_boundary_ambiguous"
    OTHER = "other"


class DatabaseType(str, Enum):
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    MONGODB = "mongodb"
    REDIS = "redis"
    ELASTICSEARCH = "elasticsearch"
    OTHER = "other"


class CloudProviderType(str, Enum):
    GCP = "gcp"
    AWS = "aws"
    AZURE = "azure"
    OTHER = "other"


class LanguageDetection(BaseModel):
    language: str
    version: str | None = None
    confidence: float = 1.0
    evidence: list[str] = []


class FrameworkDetection(BaseModel):
    framework: str
    version: str | None = None
    confidence: float = 1.0
    evidence: list[str] = []


class TechStack(BaseModel):
    languages: list[LanguageDetection] = []
    frameworks: list[FrameworkDetection] = []
    runtimes: list[str] = []
    package_managers: list[str] = []
    detection_confidence: float


class DatabaseComponent(BaseModel):
    id: str
    db_type: DatabaseType
    connection_env_var: str | None = None
    schema_file: str | None = None
    table_names: list[str] = []
    detection_evidence: list[str] = []


class LogSource(BaseModel):
    id: str
    log_type: str  # "file", "cloud_logging", "structured", "other"
    file_paths: list[str] = []
    cloud_target: str | None = None
    log_format: str | None = None
    detection_evidence: list[str] = []


class CloudProvider(BaseModel):
    provider_type: CloudProviderType
    project_id: str | None = None
    region: str | None = None
    services_detected: list[str] = []
    cli_tool: str | None = None
    detection_evidence: list[str] = []


class ScriptEntry(BaseModel):
    id: str
    source: str
    name: str
    command: str
    purpose: str | None = None
    script_path: Path | None = None
    detection_evidence: list[str] = []


class ServiceComponent(BaseModel):
    name: str
    root_path: str
    databases: list[DatabaseComponent] = []
    log_sources: list[LogSource] = []
    cloud_providers: list[CloudProvider] = []
    scripts: list[ScriptEntry] = []


class WorkspaceGap(BaseModel):
    id: str
    category: GapCategory
    description: str
    context: str
    candidates: list[str] = []
    target_id: str | None = None
    resolved: bool = False
    deferred: bool = False
    resolved_by: str | None = None


class InterviewAnswer(BaseModel):
    id: str
    gap_id: str
    question: str
    answer: str
    answered_at: datetime
    applied_to_profile: bool = False


class WorkspaceProfile(BaseModel):
    schema_version: str = "1.0"
    generated_at: datetime
    last_updated_at: datetime
    workspace_root: Path
    branch: str | None = None
    tech_stack: TechStack
    services: list[ServiceComponent] = []
    databases: list[DatabaseComponent] = []
    log_sources: list[LogSource] = []
    cloud_providers: list[CloudProvider] = []
    existing_scripts: list[ScriptEntry] = []
    gaps: list[WorkspaceGap] = []
    interview_answers: list[InterviewAnswer] = []
    investigation_status: InvestigationStatus
    notes: list[str] = []
