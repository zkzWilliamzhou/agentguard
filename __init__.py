"""AgentGuard - AI Agent Instruction File Health Check and Governance Tool.

A zero-dependency CLI for ensuring AI coding agent instruction files are
properly loaded and healthy.
"""

__version__ = "0.1.0"
__author__ = "AgentGuard Team"

from .core.model import (
    AgentId,
    HealthStatus,
    IssueType,
    Issue,
    InstructionFile,
    FileHealth,
    FixProposal,
    HealthReport,
)
from .core.scanner import Scanner, scan_repository
from .core.reporter import Reporter

__all__ = [
    "AgentId",
    "HealthStatus",
    "IssueType",
    "Issue",
    "InstructionFile",
    "FileHealth",
    "FixProposal",
    "HealthReport",
    "Scanner",
    "scan_repository",
    "Reporter",
]