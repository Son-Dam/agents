# skill-gen

**Generate workspace-specific agent skill files from your codebase.**

`skill-gen` analyzes your Git repository and produces ready-to-use
[VS Code Copilot Agent Skills](https://code.visualstudio.com/docs/copilot/copilot-extensibility-overview)
or [Claude Code](https://docs.anthropic.com/en/docs/claude-code) skill files — with **real, runnable commands** extracted from your actual repo (no placeholders).

## Features

- 🔍 **Investigates** your repo: package manifests, CI/CD workflows, Makefiles, databases, cloud config
- 🤖 **Interviews** you about gaps (or runs non-interactively)
- ⚡ **Generates** skill files with actual commands from your repo
- ✅ **Validates** generated skills (static rules, no LLM calls)
- 🔁 **Refines** skills via LLM critique-refine loop (max 2 iterations)
- 📊 **Coverage** analysis + auto-fill for missing capabilities
- 🔗 **Composes** multi-step workflow skills from atomic skills
- 🔑 **Injects** credentials non-interactively via env/dotenv/keyring

## Installation

```bash
# With uv (recommended)
uv tool install workspace-skill-gen

# With pipx
pipx install workspace-skill-gen
```

**Requirements**: Python 3.12+, GitHub Copilot or OpenAI API key

## Quick Start

```bash
# 1. Authenticate (GitHub Models — uses your Copilot credits)
skill-gen auth login

# 2. Run full pipeline on your repo
skill-gen run /path/to/your/repo --format vscode

# 3. Or step-by-step:
skill-gen investigate /path/to/repo
skill-gen interview workspace-profile.json --non-interactive
skill-gen generate workspace-profile.json --format vscode
skill-gen validate .github/skills/
skill-gen refine .github/skills/
skill-gen coverage workspace-profile.json --skills-dir .github/skills/
skill-gen compose .github/skills/
```

For detailed usage, see [quickstart.md](specs/001-workspace-skill-generator/quickstart.md).

## Output Structure

```
.github/skills/                  # VS Code format
  api/
    run-tests/SKILL.md
    deploy/SKILL.md
  skill-registry.json
  skill-registry.md

.claude/skills/                  # Claude format
  api/
    run-tests/SKILL.md
  skill-registry.json
```

## LLM Providers

By default, `skill-gen` uses **GitHub Models** (uses your existing GitHub Copilot credits):

```bash
export GITHUB_API_KEY=ghp_...
skill-gen run . --provider github_models
```

Other providers:
```bash
skill-gen run . --provider openai          # OPENAI_API_KEY
skill-gen run . --provider anthropic       # ANTHROPIC_API_KEY
```

## Development

```bash
git clone https://github.com/your-org/skill-gen
cd skill-gen
uv sync
python -m pytest tests/
```

## License

MIT
