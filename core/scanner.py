"""Scanner module for AgentGuard.

Scans repository for instruction files and applies agent-specific rules.
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

from .model import (
    AgentId,
    InstructionFile,
    Issue,
    IssueType,
    FileHealth,
    HealthStatus,
    FixProposal,
    HealthReport,
)


class AgentRule:
    """Rule for how an agent loads instruction files."""

    def __init__(
        self,
        agent_id: AgentId,
        patterns: List[str],
        extensions: List[str],
        config_file: Optional[str] = None,
        priority: str = "standard",
    ):
        self.agent_id = agent_id
        self.patterns = patterns  # Regex patterns to match file paths
        self.extensions = extensions  # Valid extensions
        self.config_file = config_file  # Config file that gated loading
        self.priority = priority  # standard, high, override


# Agent-specific rules based on official documentation
AGENT_RULES: Dict[AgentId, AgentRule] = {
    AgentId.CLAUDE: AgentRule(
        agent_id=AgentId.CLAUDE,
        patterns=[
            r"^CLAUDE\.md$",
            r"^CLAUDE\.local\.md$",
            r".*\.md$",  # All .md files
        ],
        extensions=[".md"],
        config_file=None,  # CLAUDE.md always loaded unless shadowed
    ),
    AgentId.CODEX: AgentRule(
        agent_id=AgentId.CODEX,
        patterns=[
            r"^AGENTS\.md$",
            r"^AGENTS\.local\.md$",
            r"^AGENTS\.override\.md$",
            r".*\.md$",
        ],
        extensions=[".md"],
        config_file=".codex/config.json",  # Codex requires config for some features
    ),
    AgentId.CURSOR: AgentRule(
        agent_id=AgentId.CURSOR,
        patterns=[
            r"^\.cursor/.*\.mdc?$",  # .mdc or .md in .cursor/rules
            r"^CLAUDE\.md$",
            r"^cursor_rules\.md",
        ],
        extensions=[".md", ".mdc"],
        config_file=".cursor/settings.jsonc",  # Requires cursor rules enabled
    ),
    AgentId.GEMINI: AgentRule(
        agent_id=AgentId.GEMINI,
        patterns=[
            r"^GEMINI\.md$",
            r"^gemini\.md",
            r".*\.md$",
        ],
        extensions=[".md"],
        config_file="gemini.ini",  # Requires gemini.ini configuration
    ),
    AgentId.WINDSURF: AgentRule(
        agent_id=AgentId.WINDSURF,
        patterns=[
            r"^WINDSURF\.md$",
            r"^\.windsurfrules\.md",
            r".*\.md$",
        ],
        extensions=[".md"],
        config_file=".windsurfrules",
    ),
    AgentId.ZED: AgentRule(
        agent_id=AgentId.ZED,
        patterns=[
            r"^CLAUDE\.md$",
            r"^AGENTS\.md$",
            r"^\.agentrules$",
        ],
        extensions=[".md", ""],
        config_file=".zed/settings.json",
    ),
    AgentId.AIDER: AgentRule(
        agent_id=AgentId.AIDER,
        patterns=[
            r"^AGENTS\.md$",
            r"^CLAUDE\.md$",
            r"^\.aider\.conf\.ya?ml$",
            r".*\.md$",
        ],
        extensions=[".md", ".yaml", ".yml"],
        config_file=".aider.conf.yml",
    ),
}


class Scanner:
    """Scanner for AI agent instruction files."""

    # Known instruction file patterns
    INSTRUCTION_PATTERNS = [
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "AGENTS.local.md",
        "CLAUDE.local.md",
        ".cursor/rules/",
        ".cursor/rules/*.md",
        ".cursor/*.md",
        ".aider.conf.yml",
        ".copilot-instructions.md",
    ]

    # 32KiB truncate limit for Codex
    TRUNCATE_LIMIT = 32 * 1024

    def __init__(self, root_path: str, agents: Optional[List[str]] = None):
        self.root_path = Path(root_path).resolve()
        self.agents = [AgentId(a) for a in agents] if agents else list(AgentId)
        self._instruction_files: List[InstructionFile] = []
        self._issues: Dict[str, List[Issue]] = {}

    def scan(self) -> List[InstructionFile]:
        """Scan repository for instruction files."""
        instruction_files = []

        for root, dirs, files in os.walk(self.root_path):
            # Skip hidden directories that are typically system files
            dirs[:] = [d for d in dirs if not d.startswith(".") or d in [".git", ".cursor"]]

            for filename in files:
                file_path = os.path.join(root, filename)
                rel_path = os.path.relpath(file_path, self.root_path)

                # Check if it's an instruction file
                if self._is_instruction_file(rel_path):
                    instruction_file = self._create_instruction_file(file_path, rel_path)
                    if instruction_file:
                        instruction_files.append(instruction_file)

        self._instruction_files = instruction_files
        return instruction_files

    def _is_instruction_file(self, rel_path: str) -> bool:
        """Check if a file is an instruction file."""
        filename = os.path.basename(rel_path)

        # Direct matches
        if filename in [
            "AGENTS.md",
            "CLAUDE.md",
            "GEMINI.md",
            "AGENTS.local.md",
            "CLAUDE.local.md",
            ".copilot-instructions.md",
        ]:
            return True

        # Cursor rules directory
        if rel_path.startswith(".cursor/rules/"):
            return filename.endswith((".md", ".mdc"))

        # Aider config
        if filename == ".aider.conf.yml":
            return True

        # Check patterns
        for pattern in self.INSTRUCTION_PATTERNS:
            if pattern.endswith(".md") and filename == pattern:
                return True

        return False

    def _create_instruction_file(
        self, file_path: str, rel_path: str
    ) -> Optional[InstructionFile]:
        """Create an InstructionFile object."""
        try:
            stat_info = os.stat(file_path)
            size = stat_info.st_size

            # Get git status
            in_gitignore = self._check_gitignore(rel_path)
            git_tracked = self._check_git_tracked(rel_path)

            # Read frontmatter if YAML
            frontmatter = {}
            if rel_path.endswith(".mdc"):
                frontmatter = self._parse_yaml_frontmatter(file_path)

            # Determine category
            category = self._categorize_file(rel_path)

            return InstructionFile(
                path=rel_path,
                category=category,
                size_bytes=size,
                frontmatter=frontmatter,
                in_gitignore=in_gitignore,
                git_tracked=git_tracked,
            )
        except Exception:
            return None

    def _check_gitignore(self, rel_path: str) -> bool:
        """Check if file is gitignored."""
        gitignore_path = self.root_path / ".gitignore"
        if not gitignore_path.exists():
            return False

        try:
            with open(gitignore_path, "r") as f:
                gitignore_content = f.read()

            # Simple pattern matching
            for line in gitignore_content.split("\n"):
                line = line.strip()
                if line and not line.startswith("#"):
                    if rel_path.startswith(line.rstrip("/")):
                        return True
            return False
        except Exception:
            return False

    def _check_git_tracked(self, rel_path: str) -> bool:
        """Check if file is tracked by git."""
        result = os.system(
            f'cd "{self.root_path}" && git ls-files --error-unmatch "{rel_path}" > /dev/null 2>&1'
        )
        return result == 0

    def _parse_yaml_frontmatter(self, file_path: str) -> Dict[str, Any]:
        """Parse YAML frontmatter from a .mdc file."""
        try:
            with open(file_path, "r") as f:
                content = f.read()

            # Simple regex for frontmatter
            match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
            if match:
                # Very simple parsing - just key: value pairs
                frontmatter = {}
                for line in match.group(1).split("\n"):
                    if ":" in line:
                        key, value = line.split(":", 1)
                        frontmatter[key.strip()] = value.strip()
                return frontmatter
        except Exception:
            pass
        return {}

    def _categorize_file(self, rel_path: str) -> str:
        """Categorize an instruction file."""
        if rel_path.startswith(".cursor/"):
            return "cursor_rules"
        elif rel_path.startswith(".aider"):
            return "aider_config"
        elif rel_path in ["AGENTS.md", "AGENTS.local.md", "AGENTS.override.md"]:
            return "agents_main"
        elif rel_path in ["CLAUDE.md", "CLAUDE.local.md"]:
            return "claude_primary"
        elif rel_path in ["GEMINI.md"]:
            return "gemini_primary"
        else:
            return "other"

    def analyze_health(self) -> HealthReport:
        """Analyze health of all instruction files."""
        if not self._instruction_files:
            self.scan()

        file_health_list = []
        total_issues = 0
        critical_issues = 0

        for file_info in self._instruction_files:
            health = self._analyze_file_health(file_info)
            file_health_list.append(health)
            total_issues += len(health.issues)
            critical_issues += sum(1 for i in health.issues if i.severity == "critical")

        # Calculate summary
        summary = {
            "healthy": sum(1 for f in file_health_list if f.status == HealthStatus.HEALTHY),
            "warning": sum(1 for f in file_health_list if f.status == HealthStatus.WARNING),
            "critical": sum(1 for f in file_health_list if f.status == HealthStatus.CRITICAL),
            "unknown": sum(1 for f in file_health_list if f.status == HealthStatus.UNKNOWN),
        }

        return HealthReport(
            files=tuple(file_health_list),
            summary=summary,
            total_issues=total_issues,
            critical_issues=critical_issues,
            root=str(self.root_path),
        )

    def _analyze_file_health(self, file_info: InstructionFile) -> FileHealth:
        """Analyze health of a single instruction file."""
        issues = []
        healthy_agents = []
        problematic_agents = []
        suggestions = set()

        path = file_info.path
        filename = os.path.basename(path)

        # Check for dead file (no agent loads it)
        agent_loads = self._get_agent_load_status(path)

        for agent_id, status in agent_loads.items():
            if status == "loaded":
                healthy_agents.append(agent_id)
            elif status == "problematic":
                problematic_agents.append(agent_id)

        if not healthy_agents and not problematic_agents:
            # Dead file
            issues.append(
                Issue(
                    issue_type=IssueType.DEAD_FILE,
                    severity="critical",
                    message=f"File is not loaded by any supported agent",
                    fix_suggestion=f"Rename to a supported instruction file (e.g., AGENTS.md, CLAUDE.md) or check agent configuration",
                    confidence="confirmed",
                )
            )
            suggestions.add("Rename to AGENTS.md or CLAUDE.md")

        # Check for truncation (32KiB limit)
        if file_info.size_bytes > self.TRUNCATE_LIMIT:
            issues.append(
                Issue(
                    issue_type=IssueType.TRUNCATED,
                    severity="high",
                    message=f"File size ({file_info.size_bytes} bytes) exceeds 32KiB truncate limit",
                    fix_suggestion="Split into multiple files or remove excessive documentation",
                    confidence="confirmed",
                )
            )
            suggestions.add("Split into AGENTS.md + docs/ subdirectory")

        # Check for extension issues
        valid_extensions = [".md", ".mdc", ".yml", ".yaml"]
        if not any(path.endswith(ext) for ext in valid_extensions):
            issues.append(
                Issue(
                    issue_type=IssueType.EXTENSION_IGNORED,
                    severity="medium",
                    message="File extension is not recognized by agents",
                    fix_suggestion="Rename file to use .md extension",
                    confidence="confirmed",
                )
            )
            suggestions.add("Add .md extension")

        # Check gitignore
        if file_info.in_gitignore:
            issues.append(
                Issue(
                    issue_type=IssueType.NAMING_CONFLICT,
                    severity="medium",
                    message="File is gitignored but may contain important instructions",
                    fix_suggestion="Consider removing from .gitignore",
                    confidence="heuristic",
                )
            )

        # Determine overall status
        if any(i.issue_type == IssueType.DEAD_FILE for i in issues):
            status = HealthStatus.CRITICAL
        elif any(i.severity == "high" for i in issues):
            status = HealthStatus.WARNING
        elif issues:
            status = HealthStatus.WARNING
        else:
            status = HealthStatus.HEALTHY

        return FileHealth(
            path=path,
            status=status,
            issues=issues,
            healthy_agents=healthy_agents,
            problematic_agents=problematic_agents,
            suggestions=list(suggestions),
            confidence="confirmed" if not any(i.confidence == "heuristic" for i in issues) else "heuristic",
        )

    def _get_agent_load_status(self, rel_path: str) -> Dict[AgentId, str]:
        """Get loading status for each agent."""
        status = {}
        filename = os.path.basename(rel_path)

        for agent_id, rule in AGENT_RULES.items():
            # Check if file matches patterns
            matches_pattern = any(
                re.search(p, filename) for p in rule.patterns
            ) or any(
                re.search(p, rel_path) for p in rule.patterns
            )

            # Check extension
            valid_ext = any(
                rel_path.endswith(ext) for ext in rule.extensions
            )

            # Check for override/shadown
            if filename == "AGENTS.override.md":
                status[agent_id] = "loaded"  # Override files take priority
            elif matches_pattern and valid_ext:
                status[agent_id] = "loaded"
            else:
                status[agent_id] = "not_loaded"

        return status

    def generate_fix_proposals(self) -> List[FixProposal]:
        """Generate fix proposals for issues found."""
        if not self._instruction_files:
            self.scan()

        proposals = []

        for file_info in self._instruction_files:
            health = self._analyze_file_health(file_info)

            for issue in health.issues:
                if issue.issue_type == IssueType.DEAD_FILE:
                    proposal = FixProposal(
                        file_path=file_info.path,
                        issue_type=issue.issue_type,
                        description="File is not loaded by any agent",
                        steps=[
                            "Check which agents you use in your project",
                            f"Rename {file_info.path} to AGENTS.md for general use",
                            "Or rename to CLAUDE.md for Claude Code",
                            "Or add to .cursor/rules/ for Cursor",
                        ],
                        commands=[
                            f"mv {file_info.path} AGENTS.md",
                            "git add AGENTS.md",
                        ],
                        risk_level="low",
                    )
                    proposals.append(proposal)
                elif issue.issue_type == IssueType.TRUNCATED:
                    proposal = FixProposal(
                        file_path=file_info.path,
                        issue_type=issue.issue_type,
                        description="File exceeds truncate limit",
                        steps=[
                            "Split documentation into docs/ subdirectory",
                            "Move detailed guides to separate files",
                            "Keep only essential instructions in main file",
                        ],
                        commands=[
                            "mkdir -p docs/agent-instructions",
                            f"mv {file_info.path} docs/agent-instructions/detail.md",
                        ],
                        risk_level="medium",
                    )
                    proposals.append(proposal)

        return proposals


def scan_repository(root_path: str, agents: Optional[List[str]] = None) -> HealthReport:
    """Convenience function to scan a repository and return a health report."""
    scanner = Scanner(root_path, agents)
    scanner.scan()
    return scanner.analyze_health()