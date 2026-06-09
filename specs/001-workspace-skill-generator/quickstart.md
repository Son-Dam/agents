# Quickstart: workspace-skill-gen

## Prerequisites

- Python 3.12+
- `uv` (recommended) or `pip` / `pipx`
- A GitHub account with **GitHub Copilot** subscription (free, Pro, Business, or Enterprise)
- A GitHub Personal Access Token (PAT) with `models:read` permission

> **No separate OpenAI or Anthropic account needed.** `skill-gen` uses the GitHub Models API, which runs on your GitHub Copilot AI credits.

---

## Get a GitHub API Key

1. Go to [github.com/settings/personal-access-tokens](https://github.com/settings/personal-access-tokens)
2. Click **Generate new token (fine-grained)**
3. Under **Permissions → Account permissions**, add **Models** → **Read-only**
4. Copy the token and set it in your environment:

```bash
export GITHUB_API_KEY="github_pat_..."
# Add to ~/.bashrc, ~/.zshrc, or Windows environment variables to persist
```

Verify your setup:

```bash
skill-gen auth --check
# GitHub Models: authenticated ✅
# Token source: GITHUB_API_KEY env var
```

> **Copilot Pro daily budget**: 50 high-tier + 150 low-tier requests. Each full pipeline run uses ~5–7 high-tier requests. You can run ~7–10 full pipelines per day.

---

## Installation

```bash
# Recommended: uv tool install (isolated, globally available)
uv tool install workspace-skill-gen

# Alternative: pipx
pipx install workspace-skill-gen

# Alternative: pip (virtual environment recommended)
pip install workspace-skill-gen
```

Verify installation:

```bash
skill-gen --version
```

---

## Full Pipeline (one command)

Point `skill-gen` at any Git repository and generate skills in one step:

```bash
# Generate VS Code Copilot skills (default)
skill-gen run /path/to/your-project

# Generate Claude Code skills
skill-gen run /path/to/your-project --format claude

# Or run from within the repository
cd /path/to/your-project
skill-gen run . --format vscode
```

This runs all three phases:
1. **Investigate** — analyzes files, detects tech stack, databases, logs, scripts
2. **Interview** — asks targeted questions about gaps (≤10 questions, skippable with Ctrl+C)
3. **Generate** — writes skill files to `.github/skills/` or `.claude/skills/`

---

## Step-by-Step (Phase by Phase)

Use this approach to inspect the intermediate workspace profile before generating skills.

### Phase 1: Investigate

```bash
cd /path/to/your-project
skill-gen investigate .
```

Output: `workspace-profile.json` in the current directory.

Inspect what was detected:

```bash
cat workspace-profile.json | python -m json.tool
```

### Phase 2: Interview (optional but recommended)

```bash
skill-gen interview workspace-profile.json
```

The tool will ask targeted questions only about detected gaps — for example, if two log file paths were found, it asks which one is used in production debugging. Press **Enter** to accept suggestions. Type `skip` to skip a question.

Skip all questions (CI mode):

```bash
skill-gen interview workspace-profile.json --non-interactive
```

### Phase 3: Generate Skills

```bash
# VS Code Copilot format
skill-gen generate workspace-profile.json --format vscode

# Claude Code format
skill-gen generate workspace-profile.json --format claude
```

Generated files appear in:
- **VS Code**: `.github/skills/<skill-name>/SKILL.md`
- **Claude**: `.claude/skills/<skill-name>/SKILL.md`

A skill registry is written to `{output-dir}/skill-registry.md` and `{output-dir}/skill-registry.json`.

---

## Using Generated Skills

### VS Code Copilot

Generated skills are automatically discovered by VS Code Copilot when you open the repository. Type `/` in the chat to see available skills, or reference them by name:

```
/log-extract  ← runs the workspace-specific log extraction skill
```

### Claude Code

```bash
cd /path/to/your-project
claude  # Skills in .claude/skills/ are auto-loaded
```

Use in conversation:

```
/log-extract-api  ← workspace-specific skill
```

---

## Credential Injection

Skills that reference credentials (database passwords, API keys, cloud tokens) use `{{TOKEN}}` placeholders. To resolve them at use time:

```bash
# Inject from environment variables (already in scope)
skill-gen apply .github/skills/db-query-users/SKILL.md

# Inject from a .env file
skill-gen apply .claude/skills/db-query-users/SKILL.md --env-file .env.local

# Check which tokens a skill needs
skill-gen apply SKILL.md --list-tokens
```

**Security note**: `skill-gen apply` never makes LLM API calls. Credentials are substituted locally and the resolved output is never logged.

Store secrets in the OS keyring:

```bash
# macOS / Windows / Linux
keyring set skill-gen DB_PASSWORD
# Enter value when prompted
```

---

## Re-running on an Updated Codebase

The `--merge` flag preserves your previous interview answers and re-investigates only changed files:

```bash
skill-gen run . --merge --format claude
```

Changed skills are updated; unchanged skills are left as-is. The registry is regenerated to reflect the current state.

---

## Monorepo Support

For repositories with multiple services, `skill-gen` auto-detects service boundaries and segments skills per service:

```bash
skill-gen run . --format vscode
```

Output structure:

```
.github/skills/
├── api/
│   ├── log-extract-api/SKILL.md
│   └── db-query-users/SKILL.md
├── worker/
│   ├── log-extract-worker/SKILL.md
│   └── cloud-log-prod/SKILL.md
├── workflow-incident-investigate/SKILL.md   ← cross-service workflow
└── skill-registry.md                        ← unified index for all services
```

---

## CI/CD Integration

Run in non-interactive mode to skip the interview phase. In GitHub Actions, the built-in `GITHUB_TOKEN` works automatically — no PAT required:

```bash
# GitHub Actions example (uses built-in GITHUB_TOKEN, no extra secrets needed)
- name: Regenerate workspace skills
  run: skill-gen run . --format vscode --non-interactive --merge
  env:
    GITHUB_API_KEY: ${{ secrets.GITHUB_TOKEN }}  # built-in; free with Copilot Business/Enterprise
```

For Copilot Pro (personal), set a PAT instead:

```bash
- name: Regenerate workspace skills
  run: skill-gen run . --format vscode --non-interactive
  env:
    GITHUB_API_KEY: ${{ secrets.MY_GITHUB_PAT }}
```

---

## Troubleshooting

**Investigation taking too long**: Default timeout is 60 seconds; partial results are streamed. For large codebases, use `--timeout 120`.

**"No skills generated"**: The workspace profile had no detectable databases, log sources, or scripts. Run `skill-gen investigate .` and inspect `workspace-profile.json` to see what was detected.

**Placeholder not resolved**: Run `skill-gen apply SKILL.md --list-tokens` to see which tokens are needed, then set them via environment variables or `keyring set skill-gen TOKEN_NAME`.

**Structured logs for debugging**: `skill-gen --log-format json --log-level debug investigate .` emits full structured JSON logs to stderr for diagnosing parser failures.
