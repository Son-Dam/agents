# Feature Specification: Workspace Skill Generator

**Feature Branch**: `001-workspace-skill-generator`

**Created**: 2025-01-27

**Status**: Approved

**Input**: User description: "Build a framework for understanding a workspace/application codebase and automatically generating all the highly-specific, ready-to-use skills and agents needed for that workspace."

## Clarifications

### Session 2026-06-08

- Q: Where should generated skill files be stored — which output directory convention? → A: Configurable based on user's choice of agent tool (VS Code Copilot, Claude, or others); the framework must not hardcode a single output path.
- Q: When re-run against a workspace with an existing profile, how should the framework behave? → A: Merge & diff — keep existing confirmed answers, re-investigate only changed files, re-interview only new gaps.
- Q: How should the framework handle plaintext secrets found during investigation, and how should credentials reach generated skills? → A: Skills use placeholder tokens (e.g., `{{DB_PASSWORD}}`); a dedicated non-LLM code path (CLI or code interface) handles credential injection at invocation time. LLM agents must never receive actual secret values. The investigation phase records only file path and variable name — never the value.
- Q: For a monorepo with multiple services, how should generated skills and the registry be organized? → A: Skills segmented per service sub-directory (`{output-dir}/{service}/`), with a single unified registry index at the repo root covering all services.
- Q: What is the concrete time budget for the investigation phase on a typical codebase (under 10,000 files)? → A: 60-second hard limit; stream partial results if threshold is approaching, complete remaining analysis async.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Codebase Investigation (Priority: P1)

A developer opens the Workspace Skill Generator and points it at an existing codebase (or the current workspace). The framework automatically analyzes the project: it reads source files, configuration, infrastructure definitions, CI/CD scripts, package manifests, Makefiles, and any utility scripts developers already use. It produces a structured "workspace profile" — a machine-readable summary of what was found: tech stack components, cloud providers, databases, logging frameworks, existing helper scripts, and key file paths.

**Why this priority**: This is the foundational phase. Every subsequent step depends on an accurate, thorough workspace profile. Without it, generated skills cannot contain real commands.

**Independent Test**: Can be fully tested by running the investigation against a sample repository and verifying that the output workspace profile correctly lists the detected tech stack, database types, cloud providers, and existing scripts. This alone delivers value by giving developers a validated inventory of their project's tooling landscape.

**Acceptance Scenarios**:

1. **Given** a repository with a `package.json`, a `.env.example`, a `Dockerfile`, and a `Makefile`, **When** the investigation phase runs, **Then** the workspace profile lists all detected frameworks, environment variable names, container definitions, and all make targets with their shell commands.
2. **Given** a repository containing CI/CD pipeline files (e.g., GitHub Actions, Cloud Build), **When** the investigation phase runs, **Then** the workspace profile extracts all shell commands, environment variable references, and service names used in those pipelines.
3. **Given** a repository with no conventional configuration files, **When** the investigation phase runs, **Then** the framework outputs a workspace profile with whatever it could detect and clearly marks each section as "detected" or "not found" — it does not fail or produce an empty result.
4. **Given** a polyglot repository (multiple languages, multiple services), **When** the investigation phase runs, **Then** the workspace profile identifies each service boundary separately and reports tech stack components per service.

---

### User Story 2 - Workspace-Specific Skill Generation (Priority: P1)

After the workspace profile is established, the framework generates a set of workspace-specific skill files. Each skill file is immediately usable by an LLM coding agent — it contains real commands, real file paths, and real query patterns extracted from the codebase, not placeholders. A developer should be able to take a generated skill file and have an agent use it to run a real log extraction, query a real database table, or execute a real CI check without any further configuration.

**Why this priority**: This is the core value proposition. Generic skills exist already; the unique value is specificity. Skills with hard-coded real commands eliminate runtime token waste and guesswork.

**Independent Test**: Can be fully tested by generating skills for a sample repository and verifying that at least one generated skill file (e.g., "extract recent errors from logs") contains exact, runnable commands that reference real file paths and patterns from that repository, and that running those commands against the repository produces meaningful output without modification.

**Acceptance Scenarios**:

1. **Given** a workspace profile that identifies a log directory at a specific path and a specific log format, **When** skills are generated, **Then** a "log error extraction" skill file is produced containing the exact grep pattern and exact file path for that workspace — not a generic placeholder.
2. **Given** a workspace profile that identifies a relational database schema with specific table names, **When** skills are generated, **Then** a "database query" skill file is produced containing pre-built queries for the actual tables in that schema.
3. **Given** a workspace profile that identifies cloud provider CLI tooling (e.g., cloud logging commands), **When** skills are generated, **Then** a "cloud log reading" skill file is produced containing the exact CLI command with the correct project/resource filters for that workspace.
4. **Given** a workspace profile that lists existing utility scripts, **When** skills are generated, **Then** skills that wrap those utilities reference them by their actual script path and invocation signature.
5. **Given** a workspace profile with no database detected, **When** skills are generated, **Then** no database query skill is generated — only relevant skills are produced based on what was actually detected.

---

### User Story 3 - Developer Interview (Gap Filling) (Priority: P2)

After the automated investigation phase, the framework identifies gaps — things it could not determine from static analysis alone (e.g., which log files are most relevant for debugging, what the primary developer workflow for testing is, whether a staging environment exists). It presents a focused set of clarifying questions to the developer and incorporates their answers into the workspace profile before generating skills.

**Why this priority**: Real workspaces have tribal knowledge that cannot be inferred from files alone. The interview phase bridges the gap between static analysis and what developers actually know, ensuring generated skills are maximally precise.

**Independent Test**: Can be tested independently by running only the investigation and interview phases (without final skill generation), verifying that the questions asked are specifically about gaps detected in the workspace profile (not generic questions), and that developer answers are correctly incorporated into the profile before generation proceeds.

**Acceptance Scenarios**:

1. **Given** a workspace profile where log file paths are ambiguous (multiple candidates found), **When** the interview phase runs, **Then** the framework presents the candidate paths and asks the developer which are relevant for production debugging — it does not ask generic "where are your logs?" questions.
2. **Given** a workspace profile with a detected database but missing connection string details, **When** the interview phase runs, **Then** the framework asks specifically for the connection configuration source (environment variable name, secrets manager path) rather than asking for the raw credentials.
3. **Given** a workspace profile where all key information was successfully detected, **When** the interview phase runs, **Then** the number of clarifying questions is minimal (3 or fewer) — the framework does not ask questions it can already answer.
4. **Given** a developer answer that narrows the scope (e.g., "only these two log files matter"), **When** skill generation proceeds, **Then** the generated log skills reference only the narrowed set, not all candidates from static analysis.

---

### User Story 4 - Skill Registry and Index (Priority: P2)

The framework produces a skill registry: a single index file that lists every generated skill with its name, purpose, required inputs, expected outputs, and conditions/triggers. Developers and agents can consult this registry to discover what skills exist for a workspace without opening each file individually.

**Why this priority**: As the number of generated skills grows, discoverability becomes critical. The registry allows agents to self-select the right skill for a task without exhaustive file reading.

**Independent Test**: Can be fully tested by generating skills for a sample workspace and verifying that the registry lists every skill, correctly summarizes each one's inputs/outputs, and that an agent consulting only the registry can correctly identify which skill to use for a given task scenario.

**Acceptance Scenarios**:

1. **Given** a completed skill generation run, **When** the registry is inspected, **Then** every generated skill file has a corresponding registry entry with: name, description, inputs, outputs, and trigger conditions.
2. **Given** a registry for a workspace with 10 generated skills, **When** a developer searches the registry for "database", **Then** all database-related skills are returned and non-database skills are not.
3. **Given** an agent that has access only to the registry, **When** it needs to extract recent error logs, **Then** it can identify the correct skill from the registry entry alone without reading the skill file.

---

### User Story 5 - Agent Workflow Generation (Priority: P3)

Beyond individual skills, the framework generates agent workflow definitions: orchestration logic that chains multiple skills together for common multi-step operations (e.g., "investigate a production incident" = pull logs + query DB for related records + check cloud alerts + summarize). These workflows are themselves skill files that invoke other skills, and are generated **only after** atomic skills have been validated and refined.

**Why this priority**: Single skills are valuable but many real developer tasks are multi-step. Workflows multiply the value of individual skills by encoding common task sequences specific to the workspace. Generating workflows before validating atomic skills risks composing broken references.

**Independent Test**: Can be tested independently by generating workflows for a sample workspace and verifying that at least one workflow correctly references real skill names from that workspace's registry and that the orchestration logic is coherent (steps execute in a sensible order with conditions between them).

**Acceptance Scenarios**:

1. **Given** a workspace with log extraction, DB query, and cloud alert skills generated, **When** agent workflows are generated, **Then** an "investigate production incident" workflow is produced that chains all three in the correct order with a summarization step.
2. **Given** a workspace with only log extraction skills, **When** agent workflows are generated, **Then** no workflow references DB query skills — workflows are bounded by what skills actually exist in the registry.
3. **Given** a generated workflow, **When** inspected, **Then** each step has a documented condition for proceeding to the next step and a documented fallback for when the step yields no results.

---

### User Story 6 - Skill Validation (Priority: P1)

After initial skill generation, the framework runs a static validation pass over every generated skill file. This non-LLM step catches structural errors before any LLM review time is spent: file paths that don't exist, invalid regex patterns, SQL table names not matching the detected schema, missing credential references, and duplicate skill names in the registry.

**Why this priority**: Static validation is cheap (no LLM calls), fast (<5 seconds), and catches the most common generation errors. An unvalidated skill with a wrong file path would silently fail at agent invocation time with no clear error — exactly the kind of invisible failure this framework exists to prevent.

**Independent Test**: Can be fully tested by creating a workspace profile and a set of deliberately malformed skill files (wrong paths, invalid regex, unknown table names) and verifying the validator surfaces all issues with severity, location, and suggested fix — without making any LLM calls.

**Acceptance Scenarios**:

1. **Given** a generated skill file referencing a file path that does not exist in the workspace, **When** validation runs, **Then** an ERROR-severity issue is reported for that skill with the exact path and a suggested correction.
2. **Given** a generated skill file containing an invalid grep pattern, **When** validation runs, **Then** a WARNING-severity issue is reported with the invalid regex and the compilation error.
3. **Given** two generated skills with the same `name` field in the registry, **When** validation runs, **Then** a CONFLICT-severity issue is reported and one skill is flagged for renaming before proceeding.
4. **Given** a skill file containing `{{TOKEN}}` in a command without a corresponding `CredentialRef`, **When** validation runs, **Then** an ERROR-severity issue is reported listing the unlinked token name.
5. **Given** a set of skills where all paths, patterns, and metadata are correct, **When** validation runs, **Then** zero issues are reported and the validation result is `PASS`.

---

### User Story 7 - Skill Critique and Refinement (Priority: P2)

After static validation passes, the framework runs an LLM-based critic agent that reviews each skill for semantic quality: are descriptions specific enough to be selected correctly by an agent? Do trigger phrases overlap between skills causing ambiguity? Are commands idiomatic for the detected tech stack? The critic produces a report, and a separate refiner agent applies fixes. This critique-refine loop runs a maximum of 2 iterations.

**Why this priority**: SC-006 requires 90% task-skill match accuracy. This depends almost entirely on description and trigger quality. The generator writes descriptions in one pass under pressure to produce output; the critic's adversarial perspective catches issues the generator overlooked.

**Independent Test**: Can be tested by providing a set of deliberately poor-quality skills (vague descriptions, overlapping triggers, non-idiomatic commands) and verifying the critic identifies all issues and the refiner produces corrected versions that pass a quality re-check.

**Acceptance Scenarios**:

1. **Given** two skills with overlapping trigger phrases (e.g., both triggered by "check logs"), **When** the critic runs, **Then** a TRIGGER_OVERLAP issue is reported for both, and the refiner produces distinct, non-overlapping trigger sets.
2. **Given** a skill with a vague description ("extracts errors"), **When** the critic runs, **Then** a DESCRIPTION_VAGUE issue is reported, and the refiner rewrites the description to include the specific log path and error format (e.g., "Extracts ERROR-level entries from /opt/app/app.log using grep for the last 1000 lines").
3. **Given** a skill that uses a non-idiomatic command for the detected tech stack (e.g., uses `curl` where the workspace uses `httpx`), **When** the critic runs, **Then** a COMMAND_NOT_IDIOMATIC issue is reported with the preferred alternative.
4. **Given** a skill that passes the first critic iteration with minor fixes applied, **When** the second critic iteration runs, **Then** no new issues are found and the skill is marked REFINED.
5. **Given** a skill that still has issues after 2 refinement iterations, **When** the loop terminates, **Then** the skill is written to the registry with its remaining issues listed as warnings — it is not silently dropped.

---

### User Story 8 - Coverage Analysis (Priority: P2)

After validated skills exist, the framework runs a coverage assessor that compares the workspace profile (all detected capabilities: scripts, databases, logs, cloud services) against the generated skill set. It identifies important developer workflows that are NOT yet covered by any skill, and reports them as coverage gaps. High-priority gaps trigger an additional targeted generation run.

**Why this priority**: The initial generation produces skills for what the LLM inferred from the profile. It does not guarantee that every CI/CD target, every database table, or every operational procedure has a corresponding skill. Coverage analysis provides the completeness guarantee.

**Acceptance Scenarios**:

1. **Given** a workspace with 12 `make` targets detected but only 8 wrapped as skills, **When** coverage analysis runs, **Then** the 4 missing make targets are reported as HIGH-priority coverage gaps.
2. **Given** a HIGH-priority coverage gap, **When** the framework processes it, **Then** a targeted skill generation run produces a skill for that gap, which then enters the validate → refine cycle.
3. **Given** a MEDIUM-priority coverage gap, **When** coverage analysis completes, **Then** the gap is recorded in the registry as "not yet generated" with a description — the framework does not auto-generate it without developer confirmation.

---

### Edge Cases

- What happens when the codebase contains no conventional config files, scripts, or recognizable patterns?
- How does the framework handle a monorepo with multiple disconnected services that use different tech stacks? → Skills are organized in per-service sub-directories (`{output-dir}/{service}/`); a single unified registry at the repo root indexes all services and their skills.
- What happens when detected file paths no longer exist at skill invocation time (stale skills due to codebase evolution)?
- How does the framework handle sensitive information (database credentials, API keys) found during investigation — it MUST: record only the config source (never the value) in the workspace profile; generate skills with placeholder tokens; and provide a non-LLM CLI/code injection mechanism to substitute tokens at invocation time. LLM agents must never see raw secret values.
- What happens when the developer provides contradictory answers during the interview phase (e.g., "logs are in /var/log/app" but investigation found them in `/opt/service/logs`)?
- What happens when two services share the same tech stack but have different operational patterns?
- How does the framework behave when the workspace profile from a previous run already exists — it MUST use merge & diff: retain confirmed developer answers, re-investigate only files changed since the last run, and re-interview only newly detected gaps.

## Requirements *(mandatory)*

### Functional Requirements

**Investigation Phase**

- **FR-001**: The framework MUST analyze the workspace directory to detect tech stack components (languages, frameworks, runtimes) without requiring the developer to pre-configure a manifest.
- **FR-002**: The framework MUST extract all existing shell commands, scripts, and invocation patterns from CI/CD pipeline files, Makefiles, package scripts, and any other automation artifacts found in the workspace.
- **FR-003**: The framework MUST identify database types, schema artifacts (migration files, schema definitions), and connection configuration sources (environment variable names, config file paths) present in the workspace.
- **FR-004**: The framework MUST identify log output locations — file paths, cloud provider logging services, or structured log targets — from configuration files, application code, and infrastructure definitions.
- **FR-005**: The framework MUST identify cloud provider tooling and resource identifiers (project IDs, service names, region settings) referenced in configuration or infrastructure files.
- **FR-006**: The framework MUST produce a workspace profile document that is human-readable, machine-parseable, and covers all detected components with clear "detected" vs. "not found" status per category.
- **FR-007**: The framework MUST complete the investigation phase without requiring execution of any code from the target workspace.

**Developer Interview Phase**

- **FR-008**: The framework MUST identify gaps in the workspace profile (categories where information is missing or ambiguous) and generate targeted clarifying questions — only for gaps, not for already-detected information.
- **FR-009**: The framework MUST limit the number of clarifying questions to a number that can realistically be answered in a single sitting (maximum 10 questions per run).
- **FR-010**: Each clarifying question MUST include the context from the workspace profile that motivated it, so the developer understands why it is being asked.
- **FR-011**: Developer answers MUST be merged into the workspace profile before skill generation begins, and the merged profile MUST be persisted so the interview does not need to be repeated on subsequent runs.

**Skill Generation Phase**

- **FR-012**: The framework MUST generate skill files in the user-selected agent format (VS Code Copilot `.md`, Claude `.md`, or other supported conventions), with output location configurable by the developer. Each skill file MUST contain actual commands (not placeholders) derived from the workspace profile. The framework MUST support at minimum: VS Code Copilot (`.github/skills/` convention) and Claude (`.claude/skills/` convention).
- **FR-013**: Generated skill files MUST declare structured metadata: name, description, required inputs, expected outputs, and trigger conditions.
- **FR-014**: The framework MUST generate a log extraction skill for every distinct log source detected in the workspace profile.
- **FR-015**: The framework MUST generate a database query skill for every distinct database type detected in the workspace profile, containing queries appropriate for that schema.
- **FR-016**: The framework MUST generate skills that wrap existing developer utilities and scripts found during investigation, preserving their actual invocation signatures.
- **FR-017**: The framework MUST NOT generate skills for capabilities that were not detected or confirmed during the investigation and interview phases (no speculative skills).
- **FR-018**: The framework MUST generate a skill registry index file listing all generated skills with their metadata.

**Agent Workflow Generation**

- **FR-019**: The framework MUST generate agent workflow definitions that compose individual skills into multi-step operations for common task patterns (e.g., incident investigation, deployment verification). Workflows MUST be generated only after atomic skills have been validated and refined.
- **FR-020**: Generated workflows MUST only reference skills that exist in the current workspace's skill registry and have passed validation.
- **FR-021**: Each workflow step MUST define a continuation condition and a fallback behavior if the step yields no actionable results.

**Skill Validation Phase**

- **FR-025**: The framework MUST run a static (non-LLM) validation pass after initial skill generation that checks: (a) all file paths referenced in commands exist in the workspace; (b) all regex/grep patterns are syntactically valid; (c) all SQL table names reference tables detected in the workspace profile; (d) every `{{TOKEN}}` placeholder in a command has a corresponding `CredentialRef` entry; (e) all skill names are unique within the registry. The validator MUST receive all generated skills as a single atomic batch — not sequentially — so that the uniqueness check (FR-025e) can compare all skill names simultaneously.
- **FR-026**: Validation issues MUST be reported with a severity level (ERROR / WARNING / CONFLICT), the affected skill name, the specific failing field, and a suggested fix.
- **FR-027**: Skills with ERROR-severity issues MUST NOT be written to the output directory until issues are resolved by the refiner or manually by the developer. Skills with WARNING-severity issues MAY be written with the issue documented in the registry entry.

**Skill Critique and Refinement Phase**

- **FR-028**: The framework MUST run an LLM critic agent after static validation that reviews each skill for: (a) description specificity sufficient for correct agent selection; (b) trigger phrase uniqueness across the full skill set (no overlapping triggers); (c) command idiomaticity for the detected tech stack; (d) completeness of inputs/outputs metadata.
- **FR-029**: The framework MUST run an LLM refiner agent that applies fixes for all issues raised by the critic. The critique-refine loop MUST terminate after a maximum of 2 iterations regardless of remaining issues.
- **FR-030**: Skills with unresolved issues after 2 refinement iterations MUST be included in the registry with their remaining issues listed as warnings — they MUST NOT be silently dropped.
- **FR-031**: Each refinement iteration MUST persist a `RefinementHistory` record capturing what changed between the original skill and the refined version, enabling developer review.

**Coverage Analysis Phase**

- **FR-032**: After skill validation and refinement, the framework MUST run a coverage assessor that compares the workspace profile (all detected capabilities) against the generated skill set and identifies important developer workflows not yet covered by any skill.
- **FR-033**: Coverage gaps MUST be classified by priority: HIGH (detected capability with no corresponding skill), MEDIUM (inferred workflow pattern not yet covered), LOW (speculative workflow).
- **FR-034**: HIGH-priority coverage gaps MUST automatically trigger a targeted skill generation run for the missing capability, which then enters the validate → refine cycle. MEDIUM/LOW gaps MUST be reported in the registry as "not yet generated."

**LLM Provider Abstraction**

- **FR-035**: The framework MUST implement an LLM provider abstraction layer that decouples MAF agent instantiation from a specific API endpoint. The abstraction MUST support at minimum: (a) GitHub Models API (`https://models.github.ai/inference`) as the default; (b) standard OpenAI API (`https://api.openai.com/v1`) as an alternative; (c) Anthropic API (via OpenAI-compatible interface) as an alternative. Provider selection MUST be configurable via the `SKILL_GEN_PROVIDER` environment variable (values: `github_models`, `openai`, `anthropic`) and a `ProviderConfig` entry in `.skill-gen.yaml`, enabling CI/CD pipelines to switch providers without code changes.

**Operational Requirements**

- **FR-022**: All framework operations MUST be logged in a structured, observable format so that failures in any phase can be diagnosed without re-running the framework.
- **FR-023**: The framework MUST operate as a composable agent capability with a single, clearly-stated purpose per phase — each phase MUST be independently invokable. The full pipeline phases are: investigate → interview → generate → validate → refine → coverage → compose.
- **FR-024**: The framework MUST handle sensitive values found during investigation as follows: (a) only the configuration source (file path, environment variable name, secrets manager key path) is recorded in the workspace profile — the actual value is never stored; (b) generated skill files MUST use placeholder tokens (e.g., `{{ENV_VAR_NAME}}`) wherever a credential or secret is required; (c) a dedicated non-LLM credential injection mechanism (CLI command or code interface) MUST be provided that substitutes placeholder tokens with real values at skill invocation time, without routing secrets through an LLM. LLM agents MUST never receive raw secret values.

- **FR-036**: The `skill-gen run` orchestrator MUST implement the following failure-recovery policy: if any pipeline phase fails with a non-zero exit code, the orchestrator MUST (a) preserve all output written to disk by completed earlier phases; (b) exit with the failed phase's error code; (c) log the failed phase name and structured error details. The developer MUST be able to resume from the failed phase by re-invoking the individual subcommand or re-running `skill-gen run --from-phase <phase>` on the unchanged output.

- **FR-037**: When an LLM agent returns a response that cannot be parsed as the expected Pydantic model (`response.value` is `None` or fails Pydantic validation), the framework MUST: (a) log the raw LLM response at DEBUG level; (b) retry the agent call up to 3 times with exponential backoff (1 s, 2 s, 4 s); (c) if all retries are exhausted, exit the phase with a `STRUCTURED_OUTPUT_PARSE_FAILURE` structured error. For transient network/HTTP failures: HTTP 5xx and connection errors MUST be retried up to 3 times; HTTP 429 rate-limit responses MUST respect the `Retry-After` header if present, otherwise use exponential backoff. All retry state MUST be preserved on disk before retrying.

- **FR-038**: When the developer interrupts the interview phase (via Ctrl+C, `--non-interactive`, or `--max-questions` exhaustion), the framework MUST: (a) persist all answers received so far to the workspace profile (incremental save); (b) mark all unanswered gaps as `deferred=True`; (c) proceed to skill generation with the partial profile without requiring developer confirmation. Generated skills produced from a partially-answered profile MUST have their corresponding registry entries annotated with `context_completeness: partial` indicating that deferred gaps may reduce skill quality.

- **FR-039**: After the validate → refine cycle completes, skills that remain blocked by `ValidationSeverity.ERROR` issues (FR-027 gate) MUST be treated as uncovered capabilities by the coverage assessor: their source `profile_entity_ids` are not counted as covered, and the coverage assessor MUST report them as HIGH-priority gaps (triggering one additional targeted re-generation attempt via FR-034). If the re-generated replacement skill also fails ERROR-level validation after the validate → refine cycle, the gap MUST be written to the registry as `generation_status: FAILED` with the error details — no further automatic retry. This prevents infinite generation loops while ensuring all capabilities have an attempt path.

### Key Entities

- **Workspace Profile**: A structured document capturing everything the investigation and interview phases learned about a workspace — tech stack, detected tools, file paths, existing scripts, cloud resources, database schemas, developer-provided answers. This is the source of truth for skill generation.
- **Skill File**: A Markdown document following the Agent Skills open standard that encodes a single, executable capability with real commands for a specific workspace. Contains metadata (inputs, outputs, triggers) and the actual operational content.
- **Skill Registry**: An index document at the repository root listing all generated skill files across all services with their metadata, enabling discovery without reading individual skill files. In monorepos, the registry spans all service sub-directories. Each entry includes a `validation_status` and any outstanding warnings.
- **Workspace Gap**: A category in the workspace profile where information is missing or ambiguous after automated investigation, requiring developer input.
- **Agent Workflow**: A skill file that orchestrates multiple validated individual skills in a defined sequence with conditional logic, representing a complete multi-step developer task.
- **Investigation Report**: A human-readable summary of what the investigation phase found, including a per-category status (detected/not found/ambiguous) and confidence level.
- **ValidationIssue**: A single problem found during static validation, with severity (ERROR/WARNING/CONFLICT), the affected skill name, the failing field, and a suggested fix.
- **CritiqueReport**: The LLM critic's findings for a set of skills after one review iteration — lists issues per skill with type (DESCRIPTION_VAGUE, TRIGGER_OVERLAP, COMMAND_NOT_IDIOMATIC, METADATA_INCOMPLETE) and suggested fixes.
- **RefinementHistory**: A record of what changed in a skill between generation and final refined state — tracks original value, changed value, and which critic issue motivated the change.
- **CoverageGap**: A developer workflow capability detected in the workspace profile that has no corresponding skill — classified as HIGH/MEDIUM/LOW priority.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can go from a fresh codebase to a complete set of workspace-specific, immediately-runnable skill files in a single session without manually authoring any skill content.
- **SC-002**: At least 80% of generated skill files contain commands that run successfully against the target workspace on first invocation, without modification by the developer.
- **SC-003**: The investigation phase MUST complete on a typical application codebase (under 10,000 files) within **60 seconds** (hard limit). If approaching the threshold, the framework MUST stream partial results and complete remaining analysis asynchronously — it must not block the developer indefinitely.
- **SC-004**: The developer interview phase requires no more than 10 targeted questions to produce a complete workspace profile — developers can answer all questions in under 5 minutes.
- **SC-005**: An LLM agent using workspace-specific skills completes a common diagnostic task (e.g., finding recent errors in logs) in fewer interactions than the same agent using generic skills for the same workspace.
- **SC-006**: The skill registry enables an agent to identify the correct skill for a given task without reading any individual skill files — selection from the registry alone achieves at least 90% task-skill match accuracy.
- **SC-007**: All framework operations produce structured, observable output that allows a developer to diagnose any failure without re-running the framework.
- **SC-008**: Generated skills remain valid (commands continue to work) for at least the lifetime of a single feature development cycle without manual updates, assuming the workspace structure does not change.

## Assumptions

- The framework operates in read-only mode during the investigation phase — it does not execute application code, run database migrations, or modify the workspace.
- The initial version targets developer workstations and CI environments; production runtime environments are out of scope for v1.
- Skill files are generated in the developer's choice of agent format (VS Code Copilot, Claude, or other supported conventions). The output location and format are configurable; the framework ships with built-in adapters for at least VS Code Copilot (`.github/skills/`) and Claude (`.claude/skills/`) conventions.
- Developers have the necessary permissions to read all files in the workspace they point the framework at.
- The framework does not manage credential rotation or secrets — it only records configuration sources (env var names, secrets manager paths) and injects credentials via a dedicated non-LLM CLI/code path at invocation time.
- A "workspace" for this feature means a single Git repository root; multi-repository workspace federation is out of scope for v1.
- The workspace profile and generated skills are stored within the repository (in a conventional directory) so they can be version-controlled alongside the codebase.
- Skill staleness (commands becoming invalid as the codebase evolves) is a known limitation of v1 — regeneration is the resolution path, not automatic update.
- The framework produces artifacts intended for use with the developer's chosen LLM agent tool (VS Code Copilot, Claude, or other supported conventions); v1 ships adapters for at least two agent conventions.
- When a workspace profile already exists from a prior run, the framework MUST merge & diff: preserve confirmed developer answers, re-investigate only changed files, and re-interview only newly detected gaps.
