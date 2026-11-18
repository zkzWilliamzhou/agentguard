# AgentGuard Roadmap

## Version History

- **v0.1.0** (2026-11-17) - Initial release
  - Core scanning engine
  - Health analysis for 8 AI agents
  - Text, JSON, HTML report formats
  - MCP protocol support
  - CI/CD integration support

## Upcoming Releases

### v0.2.0 (2026-12-01) - MCP Integration & Live Probing
- [ ] MCP tool: `agentguard_probe_session` - Validate AI agent loading in live sessions
- [ ] MCP resource: `agentguard://session/{session_id}` - View session details
- [ ] Live-session probing plugin (e.g., `codex debug prompt-input`)
- [ ] GitHub Actions workflow for CI/CD integration

### v0.3.0 (2026-12-15) - Advanced Features
- [ ] Configuration file support (`.agentguard.yml`)
- [ ] Custom agent definitions
- [ ] Plugin system for new agents
- [ ] Differential scanning (compare before/after changes)

### v1.0.0 (2027-01-15) - Stable Release
- [ ] Full documentation website
- [ ] Community-contributed agent rules
- [ ] Enterprise features (policy management, team sharing)
- [ ] IDE extensions (VS Code, Jetbrains)

## GitHub Stars Target Progress

| Milestone | Stars | Target Date |
|-----------|-------|-------------|
| Launch | 100 | 2026-11-20 |
| Early Adoption | 500 | 2026-12-05 |
| Growth Phase | 2,000 | 2027-01-15 |
| Feature Complete | 5,000 | 2027-03-01 |
| **10k+ Stars** | **10,000** | **2027-05-01** |

## Marketing & Community

### First Month Goals
- [ ] Create demo repository showing real-world usage
- [ ] Write blog post comparing AgentGuard vs other tools
- [ ] Share on Hacker News, Reddit (r/Programming, r/ArtificialInteligence)
- [ ] Reach out to AI coding agent communities (Claude, Cursor, CodeWhisperer)

### Key Differentiators
1. **Zero Dependencies** - Python standard library only
2. **Multi-Agent Support** - Covers 8+ AI coding agents
3. **MCP Integration** - Direct integration with AI coding agents
4. **Determinism** - Consistent, reproducible output
5. **Security** - No network calls, read-only operations

## Development Principles

1. **Zero Dependencies** - Python standard library only
2. **Determinism** - Output must be identical for same input
3. **Read-Only** - Never modifies user files
4. **No Network Calls** - Offline operation by default
5. **Security First** - Sanitize all inputs, validate paths

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.