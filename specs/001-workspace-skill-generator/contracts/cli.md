# CLI Contracts: skill-gen

This document defines the complete CLI interface contract for the `skill-gen` tool.
All subcommands are independently invokable (FR-023). All errors emit structured JSON to stderr.

---

## Root Command

```
skill-gen [OPTIONS] COMMAND [ARGS]...
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--version` | flag | — | Print version and exit |
| `--log-format` | `json\|text` | `text` | Structured log output format |
| `--log-level` | `debug\|info\|warn\|error` | `info` | Minimum log level |

---

## Subcommand: `auth`

Validates the GitHub Models API token and reports rate tier and remaining daily budget. **NON-LLM** — makes a lightweight catalog API call only.

```
skill-gen auth [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--check` | flag | on | Validate token and print rate tier status |
| `--token` | str | `$GITHUB_API_KEY` | Override the token to validate |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Token valid; rate tier printed |
| 1 | Token invalid or `models:read` permission missing |
| 2 | GitHub Models API unreachable |

**Stdout** (on success):
```
GitHub Models: authenticated ✅
Rate tier: Copilot Pro
High-tier remaining today: 43/50 requests
Low-tier remaining today: 147/150 requests
Special-tier (o4-mini) remaining: 11/12 requests
```

### `auth login`

Initiates the OAuth2 Device Flow to obtain and store a GitHub OAuth token. Displays a user code and verification URL; the developer completes authorization in a browser.

```
skill-gen auth login [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--scope` | str | `models:read` | OAuth scope to request |
| `--keyring` | flag | on | Store token in OS keyring after authorization |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Token obtained and stored successfully |
| 1 | Authorization failed (device code expired or access denied) |
| 2 | GitHub OAuth endpoint unreachable |
| 130 | User cancelled (Ctrl-C during polling) |

**Stdout** (on success):
```
! First, copy your one-time code: ABCD-1234
Then open:  https://github.com/login/device
Waiting for authorization...
✅ Authorized — token stored in OS keyring (key: skill-gen/github)
```

**Stderr** (on failure):
```json
{"error": "device_flow_failed", "reason": "authorization_pending_timeout", "phase": "auth_login"}
```

---

## Subcommand: `investigate`

Runs the investigation phase. Analyzes the target workspace and produces a workspace profile.

```
skill-gen investigate [PATH] [OPTIONS]
```

| Argument/Option | Type | Default | Description |
|-----------------|------|---------|-------------|
| `PATH` | path | `.` (cwd) | Root of the Git repository to investigate |
| `--output` / `-o` | path | `./workspace-profile.json` | Output path for the workspace profile |
| `--merge` | flag | off | Merge into existing profile (merge & diff mode, FR-011) |
| `--service` | str | — | Investigate only this service sub-directory (monorepo) |
| `--timeout` | int | `60` | Maximum seconds before streaming partial results (SC-003) |
| `--format` | `json\|yaml` | `json` | Output format for the workspace profile |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Investigation complete; profile written |
| 1 | Investigation failed (structured error to stderr) |
| 2 | Invalid arguments |
| 3 | Timeout reached; partial profile written (exit 0 variant — still writes output) |

**Stdout**: Path to the written profile file (e.g., `./workspace-profile.json`)  
**Stderr**: Structured JSON log lines; final error object on exit code 1

**Error schema** (stderr, exit code 1):
```json
{
  "error": "INVESTIGATION_FAILED",
  "phase": "investigate",
  "message": "Cannot read workspace root: /nonexistent",
  "path": "/nonexistent",
  "timestamp": "2026-06-09T00:00:00Z"
}
```

---

## Subcommand: `interview`

Runs the developer interview phase. Reads a workspace profile, identifies gaps, and asks targeted questions. Merges answers into the profile.

```
skill-gen interview [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--profile` / `-p` | path | `./workspace-profile.json` | Workspace profile to read gaps from |
| `--output` / `-o` | path | same as `--profile` | Write updated profile to this path |
| `--max-questions` | int | `10` | Maximum questions to ask (FR-009) |
| `--non-interactive` | flag | off | Skip interview; mark all gaps as deferred (for CI environments) |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Interview complete; updated profile written |
| 1 | Profile not found or unreadable |
| 2 | Invalid arguments |

**Behavior**: Presents questions interactively via `rich` prompts. Each accepted answer is immediately persisted to the profile file (incremental save). With `--non-interactive`, all gaps are left unresolved and marked `deferred=True` in the profile.

**Precondition**: Profile must exist (run `skill-gen investigate` first). If profile has no gaps, outputs `"No gaps detected — interview not required"` and exits 0.

---

## Subcommand: `generate`

Runs the skill generation phase. Reads a workspace profile and generates skill files in the target agent format.

```
skill-gen generate [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--profile` / `-p` | path | `./workspace-profile.json` | Workspace profile to generate skills from |
| `--format` / `-f` | `vscode\|claude` | `vscode` | Output agent format |
| `--output-dir` / `-o` | path | format-specific default | Root directory for generated skill files |
| `--dry-run` | flag | off | Print what would be generated without writing files |
| `--overwrite` | flag | off | Overwrite existing skill files (default: skip existing) |

**Format-specific output defaults**:

| Format | Default output dir |
|--------|------------------|
| `vscode` | `.github/skills/` |
| `claude` | `.claude/skills/` |

**Monorepo output** (when profile contains `services`):
- Skills written to `{output-dir}/{service-name}/{skill-name}/SKILL.md`
- Registry written to `{output-dir}/skill-registry.json` and `{output-dir}/skill-registry.md`

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Generation complete; skill files written |
| 1 | Profile not found, unreadable, or invalid |
| 2 | Invalid arguments |
| 4 | No skills could be generated (profile contains no detectable capabilities) |

**Stdout** (on success):
```
Generated 7 skill files → .github/skills/
  api/log-extract/SKILL.md
  api/db-query-users/SKILL.md
  api/cloud-log-prod/SKILL.md
  worker/log-extract/SKILL.md
  (shared) workflow-incident-investigate/SKILL.md
Skill registry → .github/skills/skill-registry.json
```

---

## Subcommand: `apply`

**NON-LLM.** Substitutes `{{TOKEN}}` credential placeholders in a skill file at invocation time. LLM agents are never involved. This command is purely deterministic.

```
skill-gen apply [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--input` / `-i` | path | **required** | Skill file with `{{TOKEN}}` placeholders |
| `--output` / `-o` | path | stdout | Write resolved file here; use `-` for stdout |
| `--env-file` / `-e` | path | `.env` | `.env` file for credential lookup |
| `--keyring` | flag | off | Also check OS keyring (macOS Keychain / Win Credential Locker) |
| `--fail-on-missing` | flag | off | Exit 1 if any placeholder is unresolved |
| `--list-tokens` | flag | off | Print all `{{TOKEN}}` names found in input file, then exit |

**Credential resolution priority** (highest to lowest):
1. OS environment variables (`os.environ`)
2. `.env` file (if `--env-file` specified and file exists)
3. OS keyring (if `--keyring` flag set)
4. Leave placeholder unresolved (or exit 1 if `--fail-on-missing`)

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | All placeholders resolved; output written |
| 1 | One or more placeholders unresolved and `--fail-on-missing` set |
| 2 | Invalid arguments |
| 3 | Input file not found |

**Security contract**:
- This command MUST NOT make any LLM API calls
- Resolved values MUST NOT appear in any log output
- `--dry-run` is not available for this command (it would leak secret values to stdout)

---

## Subcommand: `validate`

**NON-LLM.** Runs static validation checks against generated skill files. No LLM calls.

```
skill-gen validate [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--skills-dir` / `-s` | path | auto-detect from profile | Directory containing generated SKILL.md files |
| `--profile` / `-p` | path | `./workspace-profile.json` | Workspace profile for cross-referencing |
| `--fix` | flag | off | Auto-apply fixes for issues where a `suggested_fix` is deterministic |
| `--output` / `-o` | path | stdout | Write validation report JSON to this path |

**Rules executed** (all non-LLM, all must pass for overall PASS):

| Rule | Severity | What it checks |
|------|----------|----------------|
| `path_rule` | ERROR | All file paths in commands exist in workspace |
| `regex_rule` | WARNING | All grep/regex patterns are syntactically valid (Python `re.compile`) |
| `schema_rule` | WARNING | All SQL table names are in the detected schema |
| `token_rule` | ERROR | Every `{{TOKEN}}` in a command has a `CredentialRef` entry |
| `uniqueness_rule` | CONFLICT | No two skills share the same `name` in the registry |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | All skills PASS or WARN (no ERROR or CONFLICT) |
| 1 | One or more ERROR or CONFLICT issues found |
| 2 | Invalid arguments |
| 3 | Skills directory not found |

---

## Subcommand: `refine`

Runs the LLM critic → refiner loop. Reads validated skill files, critiques them, and applies fixes. Writes refined skills back to the same paths.

```
skill-gen refine [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--skills-dir` / `-s` | path | auto-detect | Directory of validated skill files |
| `--max-iterations` | int | `2` | Maximum critique-refine cycles (FR-029) |
| `--output-history` | path | `./refinement-history.json` | Write RefinementHistory to this path |
| `--dry-run` | flag | off | Show what would change without writing files |

**Phase sequence** (per iteration):
1. `critic_agent` reviews all skills → `CritiqueReport`
2. If zero issues: exit early (loop terminates)
3. `refiner_agent` applies all `must_fix` and `should_fix` issues → updated skill files
4. Skills are written back to disk
5. Next iteration begins (if `iteration < max_iterations`)

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | All skills clean after refinement (or max iterations reached) |
| 1 | LLM API error during critique or refinement |
| 2 | Invalid arguments |
| 3 | Skills directory not found |

---

## Subcommand: `coverage`

Runs the coverage assessor. Compares the workspace profile against the skill registry and identifies gaps. HIGH-priority gaps trigger automatic skill generation.

```
skill-gen coverage [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--profile` / `-p` | path | `./workspace-profile.json` | Workspace profile |
| `--skills-dir` / `-s` | path | auto-detect | Skills directory to assess coverage against |
| `--auto-generate` | flag | on | Auto-generate skills for HIGH-priority gaps |
| `--output` / `-o` | path | stdout | Write coverage report JSON |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Coverage complete; report written |
| 1 | LLM API error |
| 2 | Invalid arguments |
| 4 | No detectable capabilities in profile (nothing to assess) |

---

## Subcommand: `compose`

Generates agent workflow definitions from the validated skill registry. Workflows are themselves SKILL.md files that orchestrate atomic skills.

```
skill-gen compose [OPTIONS]
```

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `--skills-dir` / `-s` | path | auto-detect | Validated skills to compose workflows from |
| `--profile` / `-p` | path | `./workspace-profile.json` | For context on common developer task patterns |
| `--output-dir` / `-o` | path | same as `--skills-dir` | Where to write generated workflow skill files |

**Exit codes**:

| Code | Meaning |
|------|---------|
| 0 | Workflows generated |
| 1 | LLM API error |
| 2 | Invalid arguments |
| 5 | Fewer than 2 validated skills available (cannot compose a meaningful workflow) |

---

## Subcommand: `run`

Full pipeline shortcut: runs all 5 phases in sequence:
`investigate` → `interview` → `generate` → `validate` → `refine` → `coverage` → `compose`

```
skill-gen run [PATH] [OPTIONS]
```

| Argument/Option | Type | Default | Description |
|-----------------|------|---------|-------------|
| `PATH` | path | `.` | Repository root |
| `--format` / `-f` | `vscode\|claude` | `vscode` | Output agent format |
| `--output-dir` / `-o` | path | format-specific | Skill output directory |
| `--non-interactive` | flag | off | Skip interview phase (CI mode) |
| `--merge` | flag | off | Merge into existing profile |
| `--profile` | path | `./workspace-profile.json` | Profile path (read/write) |
| `--max-refine-iterations` | int | `2` | Max critique-refine cycles |
| `--skip-compose` | flag | off | Skip workflow composition (faster for skill-only runs) |

**Exit codes**: First non-zero exit code from any phase propagates. A phase failure does not run subsequent phases.

---

## Structured Error Format (all subcommands)

All errors to stderr are newline-delimited JSON:

```json
{
  "level": "error",
  "error_code": "PARSER_FAILED",
  "phase": "investigate",
  "parser": "db_parser",
  "file": "migrations/0001_initial.sql",
  "message": "Failed to parse SQL migration: unexpected token at line 42",
  "timestamp": "2026-06-09T00:00:00Z"
}
```

**Standard error codes**:

| Code | Subcommand | Trigger |
|------|-----------|---------|
| `WORKSPACE_NOT_FOUND` | investigate | PATH does not exist or is not a git repo |
| `PARSER_FAILED` | investigate | A file parser encountered an unexpected format |
| `PROFILE_NOT_FOUND` | interview, generate | `--profile` path does not exist |
| `PROFILE_INVALID` | interview, generate | Profile JSON fails schema validation |
| `NO_GAPS_FOUND` | interview | Profile has no unresolved gaps |
| `NO_SKILLS_GENERATED` | generate | Profile produced zero skill candidates |
| `PLACEHOLDER_UNRESOLVED` | apply | `{{TOKEN}}` not found in any credential source |
| `INPUT_NOT_FOUND` | apply | `--input` file does not exist |
