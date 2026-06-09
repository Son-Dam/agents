# Research: Workspace Skill Generator

**Phase 0 Research** — resolved all NEEDS CLARIFICATION items from Technical Context

---

## Decision 1: Language — Python 3.11+

**Decision**: Python 3.11+

**Rationale**: Python wins decisively (~3x development speed advantage) for this use case:
- `tomllib` is stdlib since 3.11 — zero-dep TOML parsing for config files
- `ast` stdlib gives native deep code analysis for Python codebases
- `pathlib` + `glob` are idiomatically powerful for file tree walking
- The entire LLM agent ecosystem (PydanticAI, LangGraph, AutoGen, CrewAI) is Python-first
- `Typer` produces a full-featured CLI in ~10 lines of code vs equivalent .NET boilerplate
- Distribution: `uv tool install skill-gen` / `pipx install skill-gen` — single command, no runtime dependencies for users

**Alternatives considered**:
- **C# + Semantic Kernel**: Strong typing, Roslyn for C# code analysis, but: only MAF/SK in the agent space (ecosystem monopoly is Python); `.NET self-contained` publish produces 50-100MB binaries; TOML/YAML parsing ecosystem is thinner; C# is only clearly better if targeting VS Code extension internals or .NET plugin integration — which this project does not need.
- **TypeScript + LangGraph.js**: Cross-runtime, but agent ecosystem maturity is behind Python; file system analysis libraries weaker; test ecosystem (Vitest/Jest) adequate but not better than pytest.

---

## Decision 2: Agent Framework — Microsoft Agent Framework (MAF) Python

**Decision**: Microsoft Agent Framework (MAF) Python — `agent-framework` + `agent-framework-openai` + `agent-framework-github-copilot`

**Rationale**: MAF Python (latest docs, 2026) fully supports typed Pydantic structured outputs via `options={"response_format": PersonInfo}`. The response `.value` property returns a validated Pydantic model instance — functionally equivalent to PydanticAI's `output_type=`. This eliminates the only remaining concern about MAF for this pipeline.

```python
from pydantic import BaseModel
from agent_framework.openai import OpenAIChatCompletionClient

class InvestigationResult(BaseModel):
    components: list[DetectedComponent]
    log_sources: list[LogSource]
    databases: list[DatabaseInfo]

# OpenAIChatCompletionClient pointed at GitHub Models (uses Copilot credits)
agent = OpenAIChatCompletionClient(
    model="openai/gpt-4o-mini",
    base_url="https://models.github.ai/inference",
    api_key=os.environ["GITHUB_API_KEY"],
).as_agent(
    name="InvestigationAgent",
    instructions="Analyze this codebase and extract components...",
)

response = await agent.run(codebase_summary, options={"response_format": InvestigationResult})
result: InvestigationResult = response.value  # typed Pydantic instance ✅
```

Additional MAF advantages over PydanticAI for this project:
- **`GitHubCopilotAgent`** available for phases that need shell/file execution (via Copilot SDK, zero-config auth)
- **MCP server support** built-in (local stdio + remote HTTP) — useful for future skill deployment targets
- **`InMemoryHistoryProvider`** for multi-turn interview phase conversations
- **Context providers** (`context_providers=[...]`) run before/after each invocation — clean pattern for injecting codebase context without global state
- **Streaming** built-in with `agent.run(..., stream=True)` returning a `ResponseStream`
- **Officially supported by Microsoft** — long-term maintenance guaranteed; Semantic Kernel (predecessor) is entering maintenance mode

**Alternatives considered**:
- **PydanticAI**: Previous primary choice. Strong typed inter-phase contracts. Not chosen because: MAF now provides the same typed Pydantic outputs (`response.value`), plus superior tool integration (MCP, shell access) and the GitHub Copilot zero-config auth path. Remains a valid alternative if MAF packaging proves heavy.
- **LangGraph 1.2.4**: `interrupt()` for human-in-the-loop interview phase is best-in-class, checkpointing for resume across sessions is useful. Downside: requires `langchain-core` dep; graph DSL is more overhead than needed for a linear 7-phase pipeline. **Use LangGraph in v2 if checkpoint/resume between runs is required.**
- **Microsoft AutoGen 0.7.5**: `GraphFlow` / `DiGraphBuilder` maps to the pipeline structure, but `GraphFlow` is explicitly marked **experimental** as of 0.7.5.
- **CrewAI**: Role-based agents good for open-ended multi-agent tasks; unjustified for a fixed linear pipeline.
- **Semantic Kernel**: Explicitly entering maintenance mode, superseded by MAF. Avoid for new projects.

---

## Decision 3: CLI Framework — Typer 0.12+

**Decision**: Typer 0.12+

**Rationale**: Typer generates full CLI with subcommands, `--help`, shell completion, and rich error messages from Python type hints alone. Zero boilerplate for the subcommand pattern this project requires (`skill-gen investigate`, `skill-gen interview`, `skill-gen generate`, `skill-gen apply`, `skill-gen run`).

**Alternatives considered**: `Click 8.x` — Typer is built on Click; prefer Typer for less boilerplate. `argparse` — stdlib but verbose. `System.CommandLine` (C#) — eliminated with C# decision.

---

## Decision 4: Credential Injection — Separate `apply` Subcommand

**Decision**: Non-LLM `skill-gen apply` subcommand with `{{TOKEN}}` placeholder substitution. Priority order: OS environment variables → `.env` file (via `python-dotenv`) → OS keyring (via `keyring>=25`). Placeholders left unresolved if not found (no silent replacement with empty string).

**Rationale**: Separation of LLM generation (produces templates with `{{TOKEN}}`) from credential injection (substitutes tokens at use time) is the universal standard pattern (analogous to `envsubst`, Helm values, GitHub Actions `${{ secrets.TOKEN }}`). This keeps the generated template file safe to commit to VCS; the applied version is ephemeral.

The `apply` command is purely deterministic Python — zero LLM involvement. Credential priority (OS env → .env → keyring) follows the 12-factor app convention. The keyring integration (`keyring>=25`) covers macOS Keychain, Windows Credential Locker, and Linux Secret Service without requiring any external daemon.

**Alternatives considered**: Integrated into `generate` — rejected because LLM agents would need access to real secrets, violating FR-024. A dedicated secrets manager integration (Vault, AWS Secrets Manager) — deferred to v2 via the extensible priority chain in `injector.py`.

---

## Decision 5: Skill File Format — Agent Skills Open Standard

**Decision**: Generate files following the [Agent Skills open standard](https://agentskills.io/specification) (`SKILL.md` with YAML frontmatter), with target-specific extensions:

| Target | Location | Required fields | Extension fields |
|--------|----------|-----------------|-----------------|
| VS Code Copilot | `.github/skills/<name>/SKILL.md` | `name`, `description` | `argument-hint`, `user-invocable`, `context` |
| Claude Code | `.claude/skills/<name>/SKILL.md` | `name`, `description` | `when_to_use`, `arguments`, `allowed-tools`, `model`, `paths` |

The base spec (`name` + `description` required) is shared. The framework generates the base fields plus the target-specific extensions via output adapters (`vscode.py`, `claude.py`).

**Key finding**: VS Code Copilot agents (`.github/agents/*.agent.md`) and Claude sub-agents (`.claude/agents/*.md`) are **distinct from skills** — they define persistent AI personas. This project generates **skills** (reusable capability modules), not agents. However, the workflow generation phase (FR-019) generates agent workflow files in the sub-agent format since workflows are full orchestration definitions.

**Alternatives considered**: Custom Markdown format — rejected; both VS Code and Claude converge on the agentskills.io base standard, so conforming enables cross-platform compatibility out of the box.

---

## Decision 6: Structured Logging — structlog

**Decision**: `structlog` with JSON renderer for production, console renderer for development (FR-022)

**Rationale**: `structlog` provides structured, context-enriched log records (bound per phase, per file, per parser) in JSON format. The phased architecture maps naturally to bound loggers — each phase binds `phase=investigate|interview|generate` to all its log records. All parser failure modes emit `level=warning` with `category=not_found` and `file_path=...` — never silently suppress.

**Alternatives considered**: `loguru` — simpler API but less composable structured contexts. `logging` stdlib — verbose to configure for structured JSON output.

---

## Decision 7: Output Serialization — Workspace Profile

**Decision**: Workspace Profile persisted as JSON (`workspace-profile.json`) in the repository root (or `--output` path). Human-readable via `json.dumps(indent=2)`. Pydantic's `model.model_dump_json()` serializes the entire profile including nested entities.

**Rationale**: JSON is universally parseable by CI tools, editors, and subsequent `skill-gen` runs. Pydantic v2's native JSON serialization handles `Path`, `datetime`, and enum types via custom serializers. The profile is versioned with a `schema_version` field for future migration support.

**Alternatives considered**: YAML — more human-readable but requires `pyyaml` dep and round-trip formatting choices. SQLite — overkill for a single-file structured document.

---

## Open Questions (Deferred to v2)

1. **Checkpoint/resume**: If the investigation phase is interrupted (e.g., CI timeout), can it resume from partial state? → Deferred to v2; use LangGraph's checkpointing if this becomes needed.
2. **Multi-repo federation**: Multiple repositories as a single "workspace" → explicitly out of scope for v1.
3. **Auto-regeneration on codebase change**: Git hook to re-run investigation when files change → out of scope for v1 (regeneration is manual).
4. **Cloud secrets managers (Vault, AWS Secrets Manager)**: Add as credential source options in `apply` → extendable via the priority chain in `injector.py` without breaking changes.

---

## Decision 9: LLM Provider — GitHub Models API via MAF `OpenAIChatCompletionClient`

**Decision**: GitHub Models API (`https://models.github.ai/inference`) as the primary LLM provider, accessed via MAF's `OpenAIChatCompletionClient` (for structured outputs) and `GitHubCopilotAgent` (for shell/file access phases). Authentication via `GITHUB_API_KEY` (GitHub PAT with `models:read` scope, or `GITHUB_TOKEN` in Actions).

**Rationale**: GitHub Models API is OpenAI-compatible. MAF's `OpenAIChatCompletionClient` can be pointed at any OpenAI-compatible endpoint via `base_url=`. The user already has a GitHub Copilot subscription — **zero additional billing** to run the full pipeline. All OpenAI-family models on GitHub Models support `json_schema` structured output mode, which is what MAF uses for `response_format=PydanticModel`.

**MAF integration pattern**:

```python
import os
from agent_framework.openai import OpenAIChatCompletionClient, OpenAIChatClient

def make_completion_agent(model_id: str, name: str, instructions: str):
    """Agent with typed structured output support via GitHub Models."""
    return OpenAIChatCompletionClient(
        model=model_id,
        base_url="https://models.github.ai/inference",
        api_key=os.environ["GITHUB_API_KEY"],
    ).as_agent(name=name, instructions=instructions)

def make_responses_agent(model_id: str, name: str, instructions: str):
    """Agent with hosted tool support (web search, file search) via GitHub Models."""
    return OpenAIChatClient(
        model=model_id,
        base_url="https://models.github.ai/inference",
        api_key=os.environ["GITHUB_API_KEY"],
    ).as_agent(name=name, instructions=instructions)

# Typed structured output usage
investigation_agent = make_completion_agent("openai/gpt-4o-mini", "InvestigationAgent", "...")
response = await investigation_agent.run(prompt, options={"response_format": InvestigationResult})
result: InvestigationResult = response.value  # validated Pydantic model instance
```

**Per-agent model assignment** (optimised for Copilot Pro: 50 high-tier + 150 low-tier requests/day):

| Agent | GitHub Model ID | Client | Tier | Daily Budget | Rationale |
|-------|----------------|--------|------|-------------|-----------|
| Investigation | `openai/gpt-4o-mini` | `OpenAIChatCompletionClient` | Low | 150/day | Fast, cheap, excellent code analysis |
| Interview | `openai/gpt-4o-mini` | `OpenAIChatCompletionClient` | Low | Shared | Structured dialogue; low tier sufficient |
| Generation | `openai/gpt-4.1` | `OpenAIChatCompletionClient` | High | 50/day | 1M context window handles long codebases |
| Critic | `openai/o4-mini` | `OpenAIChatCompletionClient` | Special | 12/day | o-series reasoning gives best adversarial review quality |
| Refiner | `openai/gpt-4o` | `OpenAIChatCompletionClient` | High | Shared | Coherent multi-step edit application |
| Coverage | `openai/gpt-4.1-nano` | `OpenAIChatCompletionClient` | Low | Shared | Cheapest capable model; JSON output only |
| Composer | `openai/gpt-4.1` | `OpenAIChatCompletionClient` | High | Shared | Long workflow generation; 1M context |

**Rate limit awareness**: Each full `skill-gen run` consumes approximately 5-7 high-tier requests and 2-3 low-tier requests. A Copilot Pro user can run ~7-10 full pipelines per day before hitting daily high-tier limits. Copilot Business doubles this.

**`GitHubCopilotAgent` for investigation phase (optional)**:

If the user has the Copilot CLI installed, the investigation phase can optionally use `GitHubCopilotAgent` for its built-in shell/file access capabilities — enabling the agent to directly navigate the filesystem. This is an opt-in path (`--use-copilot-agent` flag); the default path uses `OpenAIChatCompletionClient` with Python-side file reading in `file_walker.py`.

```python
from agent_framework.github import GitHubCopilotAgent

# Zero-config auth — uses ~/.copilot/ SDK state
investigation_agent = GitHubCopilotAgent(
    default_options={
        "model": "gpt-5",
        "instructions": "Analyze the repository structure...",
        "on_permission_request": approve_read_only,
    }
)
# Note: result is str; parse JSON manually when using GitHubCopilotAgent
async with investigation_agent:
    result_str = await investigation_agent.run(f"Investigate: {repo_path}")
    result = InvestigationResult.model_validate_json(result_str)
```

**Alternatives considered**:
- **Direct OpenAI API**: Works identically at the framework level, but requires separate paid billing. Rejected as primary — user has Copilot subscription.
- **Azure OpenAI directly**: Same models as GitHub Models but requires Azure subscription. GitHub Models is the zero-friction path.
- **Direct Anthropic API**: Claude models are excellent for code analysis but require separate billing. Viable as future secondary provider.
- **Ollama (local models)**: Zero cost, full privacy. Trade-off: requires local server; structured output reliability from local models is lower. Recommended as v2 option via `OpenAIChatCompletionClient(base_url="http://localhost:11434/v1", api_key="ollama")`.

**Token limit implications**: GitHub Models caps input at 8k tokens (16k Enterprise, high-tier). For large codebases, `file_walker.py` chunks files before passing to agents. Each chunk gets its own agent call; results are merged in `core/investigation/analyzer.py`.

**Decision**: Separate `critic_agent` and `refiner_agent` PydanticAI agents operating in a 2-iteration bounded loop. Static `command_validator` runs before the LLM critic.

**Rationale**: The 3-phase generate-only pipeline has a fundamental quality gap: the generator LLM writes descriptions and commands under pressure to produce output, and has no adversarial feedback on its own results. The generate → static-validate → critique → refine pattern is a well-established LLM engineering pattern for improving output quality (analogous to reflection/self-refinement prompting) but structured here as *separate agents* with *different system prompts*, not self-reflection in the same context window.

**Why separate critic and refiner agents** (not one agent doing both):
- The critic has a deliberately *skeptical, adversarial* system prompt: "Find everything wrong with these skills. Be strict about description specificity and trigger uniqueness."
- The refiner has a *constructive* system prompt: "Apply exactly these fixes to these skills. Do not change anything not listed."
- Combining them in one agent produces hedged output — the LLM self-moderates between finding faults and applying fixes, producing worse results than specialised roles.

**Why static validation before LLM critic**:
- Static checks (path existence, regex compilation) take <1 second with zero LLM cost
- Surfacing structural errors first prevents the critic from wasting tokens reviewing skills that have obvious mechanical issues
- Static validation can auto-fix some issues (e.g., trim whitespace from paths, normalize table name casing) without any LLM involvement

**Why max 2 iterations** (not unlimited):
- After 2 iterations of a competent refiner, remaining issues are typically subjective (stylistic, low-impact) rather than structural
- Unbounded loops create unpredictable cost and runtime in production pipelines
- Issues surviving 2 iterations are flagged as warnings, not silently dropped — the developer can review and manually fix them

**Alternatives considered**:
- **Self-reflection (single agent)**: Ask the generator to review its own output. Rejected — models are poor critics of their own work in the same context window; separate agents with different personas produce materially better results.
- **Human review gate**: Pause after generation and wait for developer approval of each skill. Rejected — kills the "single session" experience (SC-001). Developer can always manually edit; the automatic refinement loop reduces that need.
- **Unlimited iterations**: Run until zero issues. Rejected — costs spiral and the marginal quality improvement after iteration 2 is negligible.
- **Single pass critique (no refiner, just a report)**: Show the developer what's wrong without fixing it. Partially useful but wastes the fact that most critique issues are mechanically fixable by a refiner agent.

**Implementation note**: The `critique_loop.py` orchestrator tracks `CritiqueReport.clean_skills` after each iteration. If `len(clean_skills) == len(all_skills)` before reaching max_iterations, the loop exits early — no point running more iterations when all skills are already clean.

---

## Decision 10: MAF Framework Selection — Final Comparison (Corrected)

**⚠️ Earlier research was wrong in two ways**: (1) MAF `GitHubCopilotAgent` wraps the **GitHub Copilot SDK** (`github/copilot-sdk`), NOT the `gh` CLI. (2) MAF Python `Agent` / `OpenAIChatCompletionClient` DOES support typed Pydantic structured outputs — the previous gap analysis was incorrect. **Decision changed from PydanticAI to MAF.**

---

### What MAF Python Actually Supports (2026 Docs)

**Structured outputs — MAF Python DOES have this**:

```python
from pydantic import BaseModel
from agent_framework.openai import OpenAIChatCompletionClient

class InvestigationResult(BaseModel):
    components: list[DetectedComponent]

agent = OpenAIChatCompletionClient(
    model="openai/gpt-4.1",
    base_url="https://models.github.ai/inference",
    api_key=os.environ["GITHUB_API_KEY"],
).as_agent(name="InvestigationAgent", instructions="...")

response = await agent.run(prompt, options={"response_format": InvestigationResult})
result: InvestigationResult = response.value  # ← validated Pydantic model instance ✅
```

This is functionally equivalent to PydanticAI's `output_type=InvestigationResult`. The `response.value` property returns the deserialized Pydantic model.

**`GitHubCopilotAgent` — for shell/file access phases**:

```python
from agent_framework.github import GitHubCopilotAgent

# Zero-config auth — uses ~/.copilot/ SDK state (Copilot CLI runtime)
agent = GitHubCopilotAgent(
    default_options={
        "model": "gpt-5",  # or "claude-sonnet-4"
        "instructions": "...",
        "on_permission_request": approve_read_only,
    }
)
# Returns str; use only for phases that don't need typed contracts
async with agent:
    result = await agent.run("List all files modified in the last 7 days")
```

---

### Final Corrected Comparison

| Feature | PydanticAI | MAF (`OpenAIChatCompletionClient`) | MAF (`GitHubCopilotAgent`) |
|---|---|---|---|
| Typed Pydantic outputs | ✅ `output_type=Model` | ✅ `response_format=Model` → `response.value` | ❌ str only |
| GitHub Models API | ✅ `GitHubProvider` | ✅ `base_url=models.github.ai` | N/A (uses Copilot API) |
| Auth | PAT / `GITHUB_API_KEY` | PAT / `GITHUB_API_KEY` | Zero-config (`~/.copilot/`) |
| Shell/file access | ❌ | ❌ (needs tools) | ✅ built-in |
| MCP servers | ❌ | Local only | ✅ local + remote |
| Function tools | ✅ | ✅ | ✅ |
| Streaming | ✅ | ✅ `ResponseStream` | ✅ |
| Multi-turn sessions | ✅ | ✅ | ✅ |
| Context providers | ❌ | ❌ | ✅ `context_providers=[...]` |
| `FallbackModel` | ✅ | ❌ (manual retry logic) | ❌ |
| Long-term support | ✅ (production-stable) | ✅ (MAF v1 GA) | ✅ (MAF v1 GA) |

---

### Why MAF is the Correct Choice

1. **Typed structured outputs**: MAF `OpenAIChatCompletionClient` + `response_format=PydanticModel` provides the same inter-phase type safety as PydanticAI. The concern about "MAF = string-only output" was based on outdated information.
2. **`GitHubCopilotAgent` path**: The investigation phase benefits from native shell/file access — this is a capability MAF offers that PydanticAI doesn't.
3. **Unified framework**: Using one framework (`agent-framework`) across all phases is simpler than mixing PydanticAI for typed phases and MAF for shell-access phases.
4. **Microsoft-backed longevity**: MAF is the strategic successor to Semantic Kernel with active investment. PydanticAI is production-stable but a smaller project.
5. **MCP integration**: For v2 skill deployment targets (MCP tools), MAF's native MCP support is directly valuable.

### Auth for `skill-gen` (OAuth2 Device Flow)

`skill-gen auth login` implements RFC 8628 Device Authorization Grant to obtain a GitHub OAuth token without requiring users to paste a PAT:

```python
async def github_device_flow(client_id: str) -> str:
    r = httpx.post(
        "https://github.com/login/device/code",
        data={"client_id": client_id, "scope": ""},
        headers={"Accept": "application/json"},
    )
    d = r.json()
    print(f"! First copy your one-time code: {d['user_code']}")
    print(f"  Then visit: {d['verification_uri']}")
    while True:
        await asyncio.sleep(d.get("interval", 5))
        r = httpx.post(
            "https://github.com/login/oauth/access_token",
            data={"client_id": client_id, "device_code": d["device_code"],
                  "grant_type": "urn:ietf:params:oauth:grant-type:device_code"},
            headers={"Accept": "application/json"},
        )
        p = r.json()
        if "access_token" in p:
            keyring.set_password("skill-gen", "github_token", p["access_token"])
            return p["access_token"]  # long-lived classic OAuth token; no expiry
        if p.get("error") == "slow_down":
            d["interval"] += 5
```

Token passed to MAF: `OpenAIChatCompletionClient(..., api_key=keyring.get_password("skill-gen", "github_token"))`.

Classic GitHub OAuth tokens have **no expiry** and work at `models.github.ai` via Copilot subscription lookup. Stored in OS keyring (`keyring>=25`) — macOS Keychain, Windows Credential Locker, Linux Secret Service.
