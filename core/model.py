"""Domain model for AgentGuard.

Defines the enumerations and frozen data containers for AI agent instruction
file governance. All values are plain builtins for JSON serialization.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Tuple, List, Optional


class AgentId(str, Enum):
    """Identifiers for AI coding agents supported by AgentGuard."""

    CLAUDE = "claude"
    CODEX = "codex"
    CURSOR = "cursor"
    COPILOT = "copilot"
    GEMINI = "gemini"
    WINDSURF = "windsurf"
    ZED = "zed"
    AIDER = "aider"
    OPencode = "opencode"
    CURSOR_COMET = "cursor-comet"


class HealthStatus(str, Enum):
    """Health status of an instruction file."""

    HEALTHY = "HEALTHY"  # All agents load it correctly
    WARNING = "WARNING"  # Some issues detected
    CRITICAL = "CRITICAL"  # Dead file or severe issues
    UNKNOWN = "UNKNOWN"  # Cannot determine


class IssueType(str, Enum):
    """Types of issues that can be detected."""

    DEAD_FILE = "dead_file"  # No agent loads the file
    SHADOWED = "shadowed"  # Overridden by another file
    TRUNCATED = "truncated"  # 32KiB limit exceeded
    EXTENSION_IGNORED = "extension_ignored"  # Wrong file extension
    CONFIG_GATED = "config_gated"  # Requires specific config
    NAMING_CONFLICT = "naming_conflict"  # Case-insensitive conflict
    DEPENDENCIES_MISSING = "dependencies_missing"  # Required imports missing


@dataclass(frozen=True)
class Issue:
    """A detected issue with an instruction file."""

    issue_type: IssueType
    severity: str  # critical, high, medium, low
    message: str
    fix_suggestion: str
    confidence: str  # confirmed, heuristic


@dataclass(frozen=True)
class InstructionFile:
    """A candidate instruction file discovered in a scanned repository."""

    path: str
    category: str
    size_bytes: int
    frontmatter: Dict[str, object]
    in_gitignore: bool = False
    git_tracked: bool = True


@dataclass(frozen=True)
class FileHealth:
    """Health assessment for an instruction file across all agents."""

    path: str
    status: HealthStatus
    issues: List["Issue"]
    healthy_agents: List[str]
    problematic_agents: List[str]
    suggestions: List[str]
    confidence: str  # confirmed, heuristic, unknown


@dataclass(frozen=True)
class HealthReport:
    """Complete health report for all instruction files in a repository."""

    files: Tuple[FileHealth, ...]
    summary: Dict[str, int]  # {healthy: N, warning: N, critical: N, unknown: N}
    total_issues: int
    critical_issues: int
    root: str = ""

    def __post_init__(self) -> None:
        """Coerce all sequence fields to tuples for immutability."""
        object.__setattr__(self, "files", tuple(self.files))


@dataclass(frozen=True)
class FixProposal:
    """A proposed fix for an unhealthy instruction file."""

    file_path: str
    issue_type: IssueType
    description: str
    steps: List[str]
    commands: List[str]
    risk_level: str  # low, medium, high

    @property
    def is_automated(self) -> bool:
        """Return True if fix can be applied automatically."""
        return self.risk_level == "low"