# Data Model: Workspace Skill Generator

**Phase 1 Design** — Entity definitions, relationships, and state transitions

---

## Entity Overview

```
WorkspaceProfile (root)
├── TechStack
│   ├── LanguageDetection[]
│   └── FrameworkDetection[]
├── ServiceComponent[]      ← monorepo: one per service
│   ├── DatabaseComponent[]
│   ├── LogSource[]
│   ├── CloudProvider[]
│   └── ScriptEntry[]
├── WorkspaceGap[]          ← populated by gap_detector after investigation
└── InterviewAnswer[]       ← populated by merger after interview

SkillRegistry (output)
└── SkillRegistryEntry[]
    └── → SkillFile (on disk)

CredentialToken            ← used inside SkillFile body
```

---

## Core Entities

### WorkspaceProfile

The source of truth produced by the investigation and interview phases. Persisted to `workspace-profile.json`.

```python
class WorkspaceProfile(BaseModel):
    schema_version: str = "1.0"
    generated_at: datetime
    last_updated_at: datetime
    workspace_root: Path
    branch: str | None = None

    tech_stack: TechStack
    services: list[ServiceComponent] = []      # empty list = single-service repo
    databases: list[DatabaseComponent] = []    # top-level (shared across services)
    log_sources: list[LogSource] = []
    cloud_providers: list[CloudProvider] = []
    existing_scripts: list[ScriptEntry] = []

    gaps: list[WorkspaceGap] = []
    interview_answers: list[InterviewAnswer] = []

    investigation_status: InvestigationStatus  # COMPLETE | PARTIAL | FAILED
    notes: list[str] = []                      # human-readable investigator notes
```

**Identity**: `workspace_root` path (absolute, canonical). Two profiles for the same root are the same workspace — merge & diff applies.

**Lifecycle**:
1. `PARTIAL` — investigation in progress or timed out (streaming partial)
2. `COMPLETE` — investigation finished; gaps identified
3. After interview: `interview_answers` populated; gaps resolved

---

### TechStack

```python
class TechStack(BaseModel):
    languages: list[LanguageDetection] = []
    frameworks: list[FrameworkDetection] = []
    runtimes: list[str] = []          # e.g., "Node.js 20", "JVM 21"
    package_managers: list[str] = []  # e.g., "npm", "uv", "maven"
    detection_confidence: float       # 0.0–1.0 overall confidence
```

```python
class LanguageDetection(BaseModel):
    name: str                         # "Python", "TypeScript", "Go"
    version: str | None = None        # "3.11", "5.3", "1.22"
    evidence: list[str]               # file paths that triggered detection
    confidence: float                 # 0.0–1.0

class FrameworkDetection(BaseModel):
    name: str                         # "FastAPI", "React", "Django"
    version: str | None = None
    language: str                     # parent language
    evidence: list[str]
    confidence: float
```

---

### ServiceComponent

Used in monorepos to scope per-service artifacts. For single-service repos, the top-level `WorkspaceProfile` fields are used directly and `services` is empty.

```python
class ServiceComponent(BaseModel):
    name: str                         # e.g., "api", "worker", "frontend"
    root_path: Path                   # relative to workspace_root
    tech_stack: TechStack
    databases: list[DatabaseComponent] = []
    log_sources: list[LogSource] = []
    cloud_providers: list[CloudProvider] = []
    existing_scripts: list[ScriptEntry] = []
```

**Identity**: `name` (unique within a workspace). Conflicts if two services have identical names → append `_2`, `_3`.

---

### DatabaseComponent

```python
class DatabaseType(str, Enum):
    POSTGRES = "postgres"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    MONGODB = "mongodb"
    REDIS = "redis"
    BIGQUERY = "bigquery"
    SPANNER = "spanner"
    DYNAMODB = "dynamodb"
    OTHER = "other"

class ConnectionSource(BaseModel):
    type: Literal["env_var", "config_file", "secrets_manager", "unknown"]
    reference: str                    # e.g., "DATABASE_URL", ".env", "projects/x/secrets/db"
    # Never stores the actual credential value

class DatabaseComponent(BaseModel):
    id: str                           # unique within workspace, e.g., "postgres-main"
    db_type: DatabaseType
    schema_files: list[Path] = []     # migration files, schema.sql, etc.
    connection_source: ConnectionSource
    service_name: str | None = None   # which service uses this DB
    table_names: list[str] = []       # extracted from schema if parseable
    detection_evidence: list[str]     # file paths that triggered detection
```

---

### LogSource

```python
class LogSourceType(str, Enum):
    FILE = "file"
    CLOUD_LOGGING = "cloud_logging"
    STDOUT_STRUCTURED = "stdout_structured"
    SYSLOG = "syslog"
    UNKNOWN = "unknown"

class LogSource(BaseModel):
    id: str                           # unique, e.g., "file-app-log", "gcp-cloudrun"
    source_type: LogSourceType
    path_pattern: str | None = None   # e.g., "/var/log/app/*.log", "logs/app.log"
    cloud_provider: str | None = None # "gcp", "aws", "azure"
    resource_filter: str | None = None# e.g., "resource.type=cloud_run_revision"
    project_id: str | None = None     # cloud project/account
    log_format: str | None = None     # "json", "logfmt", "plaintext"
    detection_evidence: list[str]
```

---

### CloudProvider

```python
class CloudProviderType(str, Enum):
    GCP = "gcp"
    AWS = "aws"
    AZURE = "azure"
    OTHER = "other"

class CloudProvider(BaseModel):
    provider_type: CloudProviderType
    project_id: str | None = None     # GCP project ID / AWS account ID
    region: str | None = None
    services_detected: list[str] = [] # e.g., ["Cloud Run", "Cloud SQL", "GCS"]
    cli_tool: str | None = None       # "gcloud", "aws", "az"
    detection_evidence: list[str]
```

---

### ScriptEntry

Existing scripts/commands already used by developers. Skills wrap these with no modification to invocation signature.

```python
class ScriptEntry(BaseModel):
    id: str                           # unique, e.g., "makefile-test", "npm-build"
    source: str                       # "Makefile", "package.json", "CI/CD", "shell"
    name: str                         # e.g., "make test", "npm run build"
    command: str                      # exact invocation string
    purpose: str | None = None        # inferred description
    script_path: Path | None = None   # if a standalone script file
    detection_evidence: list[str]
```

---

### WorkspaceGap

Categories where information is missing or ambiguous after static investigation.

```python
class GapCategory(str, Enum):
    LOG_PATH_AMBIGUOUS = "log_path_ambiguous"
    DB_CONNECTION_MISSING = "db_connection_missing"
    CLOUD_PROJECT_UNKNOWN = "cloud_project_unknown"
    SCRIPT_PURPOSE_UNCLEAR = "script_purpose_unclear"
    TECH_STACK_UNCERTAIN = "tech_stack_uncertain"
    SERVICE_BOUNDARY_AMBIGUOUS = "service_boundary_ambiguous"
    OTHER = "other"

class WorkspaceGap(BaseModel):
    id: str                           # unique, e.g., "gap-log-001"
    category: GapCategory
    description: str                  # human-readable explanation of the gap
    context: str                      # what was found that motivated the question
    candidates: list[str] = []        # candidate values found (e.g., ambiguous log paths)
    resolved: bool = False
    deferred: bool = False            # True when developer skipped this gap (non-interactive mode)
    resolved_by: str | None = None    # interview answer ID that resolved this
```

---

### InterviewAnswer

```python
class InterviewAnswer(BaseModel):
    id: str                           # unique, e.g., "answer-001"
    gap_id: str                       # references WorkspaceGap.id
    question: str                     # exact question asked
    answer: str                       # developer's answer
    answered_at: datetime
    applied_to_profile: bool = False  # True once merger has applied this answer
```

---

## Output Entities

### SkillFile (in-memory representation)

The in-memory representation before rendering to disk via an output adapter.

```python
class SkillInput(BaseModel):
    name: str
    description: str
    required: bool = True
    example: str | None = None

class SkillOutput(BaseModel):
    name: str
    description: str
    format: str                       # "text", "json", "file"

class CredentialRef(BaseModel):
    placeholder: str                  # e.g., "DB_PASSWORD"
    source: str                       # e.g., "env var DATABASE_URL" — never the value
    required: bool = True

class SkillType(str, Enum):
    LOG_EXTRACTION = "log_extraction"
    DB_QUERY = "db_query"
    CLOUD_LOG = "cloud_log"
    SCRIPT_WRAPPER = "script_wrapper"
    WORKFLOW = "workflow"

class SkillFile(BaseModel):
    skill_type: SkillType
    name: str                         # ≤64 chars, [a-z0-9-]
    description: str                  # ≤1024 chars
    service_name: str | None = None   # which service this skill targets
    inputs: list[SkillInput] = []
    outputs: list[SkillOutput] = []
    triggers: list[str] = []          # natural language trigger phrases
    commands: list[str]               # real, runnable commands (no placeholders)
    credential_refs: list[CredentialRef] = []
    body: str                         # full Markdown body (Jinja2-rendered)
    source_profile_ids: list[str] = []# WorkspaceProfile entity IDs that sourced this skill
```

**Validation rule**: `commands` MUST NOT contain `{{` or `}}` — credentials must be in `credential_refs` and the command must reference the corresponding `{{PLACEHOLDER}}` only via the injector at apply time. Enforcement: Pydantic validator raises `ValueError` if `commands` contain `{{...}}`.

---

### SkillRegistry

```python
class AgentFormat(str, Enum):
    VSCODE = "vscode"
    CLAUDE = "claude"

class SkillRegistryEntry(BaseModel):
    name: str
    description: str
    skill_type: SkillType
    file_path: str                    # relative path from workspace_root
    service_name: str | None = None
    inputs: list[SkillInput]
    outputs: list[SkillOutput]
    triggers: list[str]
    has_credentials: bool
    validation_status: Literal["PASS", "WARN", "ERROR"] = "PASS"
    validation_warnings: list[str] = []   # outstanding warnings after refinement
    refinement_iterations: int = 0
    coverage_gaps: list[str] = []         # gap IDs this entry resolved

class SkillRegistry(BaseModel):
    schema_version: str = "1.0"
    workspace_root: str
    generated_at: datetime
    agent_format: AgentFormat
    skill_count: int
    skills: list[SkillRegistryEntry]
```

---

## Validation & Refinement Entities

### ValidationIssue

```python
class ValidationSeverity(str, Enum):
    ERROR = "error"       # Skill MUST NOT be written to disk until resolved
    WARNING = "warning"   # Skill may be written; issue recorded in registry
    CONFLICT = "conflict" # Two skills conflict (e.g., duplicate name, overlapping triggers)

class ValidationIssueType(str, Enum):
    PATH_NOT_FOUND = "path_not_found"
    REGEX_INVALID = "regex_invalid"
    TABLE_UNKNOWN = "table_unknown"
    TOKEN_UNLINKED = "token_unlinked"
    NAME_DUPLICATE = "name_duplicate"

class ValidationIssue(BaseModel):
    severity: ValidationSeverity
    issue_type: ValidationIssueType
    skill_name: str
    field: str                        # which field has the issue (e.g., "commands[0]")
    message: str                      # human-readable description
    suggested_fix: str | None = None  # machine-applicable fix hint for refiner
    auto_fixed: bool = False          # True if static validator could fix it automatically
```

### ValidationResult

```python
class ValidationResult(BaseModel):
    run_at: datetime
    skills_checked: int
    issues: list[ValidationIssue]
    auto_fixed_count: int
    pass_count: int                   # skills with zero issues
    warn_count: int                   # skills with WARNING only
    error_count: int                  # skills with at least one ERROR
    overall: Literal["PASS", "WARN", "FAIL"]
```

---

### CritiqueIssue and CritiqueReport

```python
class CritiqueIssueType(str, Enum):
    DESCRIPTION_VAGUE = "description_vague"
    TRIGGER_OVERLAP = "trigger_overlap"
    COMMAND_NOT_IDIOMATIC = "command_not_idiomatic"
    METADATA_INCOMPLETE = "metadata_incomplete"
    SKILL_TOO_BROAD = "skill_too_broad"   # should be split into smaller skills

class CritiqueIssue(BaseModel):
    skill_name: str
    issue_type: CritiqueIssueType
    description: str                  # specific problem statement
    suggested_fix: str                # concrete rewrite or correction
    severity: Literal["must_fix", "should_fix", "consider"]

class CritiqueReport(BaseModel):
    iteration: int                    # 1 or 2
    skills_reviewed: int
    issues: list[CritiqueIssue]
    clean_skills: list[str]           # skill names with zero issues
```

### RefinementHistory

Tracks what changed between original generation and final refined state. Written to `refinement-history.json` alongside the skill registry.

```python
class FieldChange(BaseModel):
    field: str                        # e.g., "description", "triggers[1]", "commands[0]"
    original: str
    refined: str
    motivated_by: str                 # CritiqueIssue.issue_type that caused this change

class RefinementHistory(BaseModel):
    skill_name: str
    total_iterations: int
    changes: list[FieldChange]
    remaining_issues: list[CritiqueIssue]   # unresolved after max iterations
```

---

## Coverage Entities

### CoverageGap

```python
class CoverageGapPriority(str, Enum):
    HIGH = "high"     # detected capability with no corresponding skill → auto-generate
    MEDIUM = "medium" # inferred workflow not covered → report, await confirmation
    LOW = "low"       # speculative → report only

class CoverageGap(BaseModel):
    id: str                           # e.g., "gap-cov-001"
    description: str                  # what workflow/capability is missing
    priority: CoverageGapPriority
    evidence: list[str]               # profile entities that motivated this gap
    suggested_skill_name: str | None = None
    auto_generated: bool = False      # True if HIGH priority triggered generation
    generated_skill_name: str | None = None  # set after auto-generation
```

### CoverageReport

```python
class CoverageReport(BaseModel):
    run_at: datetime
    profile_capabilities_count: int   # total detected capabilities in profile
    skills_count: int                 # validated skills in registry
    coverage_ratio: float             # 0.0–1.0
    gaps: list[CoverageGap]
    auto_generated_count: int         # HIGH gaps that triggered new generation
```

---

## Agent Output Contracts

Structured outputs returned by MAF agents via `response_format=` (Pydantic models). All five types live in `src/skill_gen/models/agent_contracts.py`.

### InvestigationResult

```python
class InvestigationResult(BaseModel):
    """LLM-interpreted supplement to deterministic parsers — resolves ambiguous file content."""
    inferred_service_boundaries: list[str] = []   # service names for monorepo detection
    inferred_script_purposes: dict[str, str] = {} # script_id → inferred purpose string
    tech_stack_notes: list[str] = []              # observations about unusual stack patterns
    confidence_overrides: dict[str, float] = {}   # category → confidence score override (0–1)
```

### InterviewResult

```python
class InterviewResult(BaseModel):
    """Structured question generated by the interview agent for a single WorkspaceGap."""
    gap_id: str                               # references WorkspaceGap.id
    question_text: str                        # MUST include gap.context per FR-010
    answer_options: list[str] = []            # suggested choices (empty = freeform answer)
    default_answer: str | None = None         # suggested default if developer has no preference
    skip_if_answered: list[str] = []          # other gap_ids this answer would also resolve
```

### GenerationResult

```python
class GenerationResult(BaseModel):
    """Structured output of the generation agent for one skill type batch."""
    skills: list[SkillFile]
    skipped_capabilities: list[str] = []      # capability IDs not covered (reason included)
    generation_notes: list[str] = []          # observations about generation decisions
```

### RefinementResult

```python
class RefinementResult(BaseModel):
    """Structured output of the refiner agent after applying critic fixes for one skill."""
    skill_name: str
    refined_skill: SkillFile
    applied_fixes: list[str]                  # CritiqueIssueType values addressed
    unchanged_fields: list[str] = []          # fields intentionally left unchanged
    refiner_notes: str | None = None          # explanation of skipped fixes
```

### CompositionResult

```python
class CompositionResult(BaseModel):
    """Structured output of the composer agent."""
    workflows: list[SkillFile]                # all generated workflow-type skill files
    skipped_patterns: list[str] = []          # workflow patterns not generated (reason)
    composition_notes: list[str] = []         # observations about workflow generation
```

---

## Provider Configuration

Defined in `src/skill_gen/models/provider.py`. Supports FR-035.

```python
class LLMProvider(str, Enum):
    GITHUB_MODELS = "github_models"   # default; GitHub Copilot AI credits
    OPENAI = "openai"                 # standard OpenAI API
    ANTHROPIC = "anthropic"           # Anthropic API (via OpenAI-compatible interface)

class ProviderConfig(BaseModel):
    provider: LLMProvider = LLMProvider.GITHUB_MODELS
    base_url: str | None = None       # override API endpoint; None = provider default
    api_key_env: str = "GITHUB_API_KEY"  # env var name holding the API key
    default_model: str | None = None  # override the per-agent model assignment table
    timeout_seconds: int = 120
    max_retries: int = 3

    @property
    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url
        return {
            LLMProvider.GITHUB_MODELS: "https://models.github.ai/inference",
            LLMProvider.OPENAI: "https://api.openai.com/v1",
            LLMProvider.ANTHROPIC: "https://api.anthropic.com/v1",
        }[self.provider]
```

---

## State Transitions

```
Investigation Phase:
  WorkspaceProfile (PARTIAL) → file walker runs → parsers detect components
  → WorkspaceProfile (COMPLETE) → gap_detector runs → WorkspaceGap[] populated

Interview Phase (conditional — only if gaps exist):
  WorkspaceGap[] → interview_agent generates questions → developer answers
  → InterviewAnswer[] → merger applies to profile → WorkspaceGap.resolved = True

Generation Phase:
  WorkspaceProfile (COMPLETE, gaps resolved) → generation_agent produces SkillFile[]
  → output adapter writes SKILL.md files to disk (UNVALIDATED state)
  → registry.py produces SkillRegistry (validation_status=UNKNOWN)

Validation Phase (static, non-LLM):
  SkillFile[] → static_validator runs 5 rules → ValidationResult
  → ERROR skills: held back from final registry
  → WARN/PASS skills: proceed to critique

Critique-Refine Loop (LLM, max 2 iterations):
  SkillFile[] → critic_agent → CritiqueReport
  → refiner_agent applies fixes → updated SkillFile[]
  → RefinementHistory persisted
  → loop exits when: zero issues OR iteration == 2
  → remaining issues written as warnings to registry

Coverage Phase:
  WorkspaceProfile + SkillRegistry → coverage_agent → CoverageReport
  → HIGH gaps: trigger mini generation run → re-enter Validate → Refine cycle
  → MEDIUM/LOW gaps: written to registry as "not yet generated"

Composition Phase:
  Validated SkillRegistry → composer_agent → workflow SkillFile[]
  → workflow skills enter Validation → written to registry
```

---

## Uniqueness Rules

| Entity | Unique key | Conflict resolution |
|--------|-----------|-------------------|
| `ServiceComponent` | `name` | Append `_2`, `_3` |
| `DatabaseComponent` | `id` | `{db_type}-{ordinal}` e.g. `postgres-2` |
| `LogSource` | `id` | `{source_type}-{ordinal}` |
| `ScriptEntry` | `id` | `{source}-{name}` slugified |
| `WorkspaceGap` | `id` | `gap-{category}-{ordinal}` |
| `SkillFile` | `name` | `{service}-{skill_type}-{ordinal}` |
| `SkillRegistryEntry` | `name` | Must be globally unique in registry |
