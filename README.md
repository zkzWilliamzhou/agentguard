# AgentGuard - AI Agent Instruction File Health Check

> **Install note (2026-12-03):** this project is not yet published to npm/PyPI. Install directly from GitHub until the first registry release.

> **AgentGuard** is a zero-dependency CLI tool for ensuring your AI coding agent instruction files are properly loaded and healthy.

## Why AgentGuard?

Developers use 2+ AI coding agents (Claude Code, Cursor, Codex, Copilot, Gemini, etc.) and assume instruction files "just work." In reality, files are silently ignored:

1. **Claude Code** stops reading `AGENTS.md` if any `CLAUDE.md` exists at or above it
2. **Cursor** ignores `.md` files inside `.cursor/rules/` — only `.mdc` with frontmatter is loaded
3. **Codex** gives `AGENTS.override.md` priority over a plain `AGENTS.md` in the same directory
4. **Codex** silently truncates the merged `AGENTS.md` chain at 32 KiB
5. **Zed** uses first-match ordering, so a stale `AGENTS.md` can win over the edited one
6. **Gemini CLI** ignores `AGENTS.md` unless `context.fileName` is configured

AgentLoad applies these rules to your repository and tells you which instruction files are invisible to which agents.

## Installation

Python 3.9+ required. No third-party dependencies.

```bash
pip install "git+https://github.com/zkzWilliamzhou/agentguard.git"
# or run directly from a checkout, no install needed:
python3 -m agentguard .
```

## Usage

```bash
# 1. Scan current directory with all agents
agentguard scan .

# 2. Scan specific agents only
agentguard scan . --agents claude,cursor,codex

# 3. Generate HTML report
agentguard scan . --format html --output report.html

# 4. CI/CD fail on critical issues
agentguard scan . --fail-on-critical
# exit 0: no issues | exit 1: critical issues found | exit 2: usage/IO error

# 5. List supported agents
agentguard agents
```

## Example Output

```
AgentGuard - AI Agent Instruction File Health Report
Repository: /path/to/your/project

SUMMARY
----------------------------------------
HEALTHY      5
WARNING      2
CRITICAL     1
UNKNOWN      0
TOTAL ISSUES 8

FILE ANALYSIS
----------------------------------------
✗ README_INSTRUCTIONS.md
  Status: CRITICAL
  Healthy Agents: []
  Issues:
    [CRITICAL] File is not loaded by any supported agent
      → Fix: Rename to AGENTS.md or CLAUDE.md
```

## MCP Integration

AgentGuard provides MCP tools for AI coding agents:

```json
{
  "tools": [
    "agentguard_scan",
    "agentguard_health",
    "agentguard_fix",
    "agentguard_agents_list"
  ],
  "resources": [
    "agentguard://config",
    "agentguard://agents"
  ]
}
```

## Supported Agents

| Agent | Primary Files | Notes |
|-------|--------------|-------|
| Claude Code | CLAUDE.md, CLAUDE.local.md | Loads all .md files |
| Codex | AGENTS.md | 32 KiB truncate limit |
| Cursor | .cursor/rules/*.md, *.mdc | Requires .cursor/settings.jsonc |
| Gemini | GEMINI.md | Requires gemini.ini |
| Windsurf | *.md | Check Windsurf docs |
| Zed | CLAUDE.md, AGENTS.md | First-match wins |
| Aider | AGENTS.md, .aider.conf.yml | Reads .aider.conf |

## Development

```bash
# Run tests (using unittest for zero-dependency)
python3 tests/test_core.py

# Or with verbose output
python3 tests/test_core.py -v

# Run from source
cd agentguard
PYTHONPATH=. python3 -c "from core.scanner import scan_repository; from core.reporter import Reporter; r = scan_repository('.'); print(Reporter(r).to_text())"
```

## Roadmap

- [ ] Live-session probing plugin (e.g., `codex debug prompt-input`)
- [ ] More agents and more granular config-gate parsing
- [ ] Machine-readable rule snapshots with versioned updates
- [ ] GitHub Actions workflow for CI/CD integration

## License

MIT. See [LICENSE](LICENSE).

## Contributing

Contributions welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.