#!/usr/bin/env python3
"""Command-line interface for AgentGuard.

A zero-dependency CLI for AI agent instruction file governance.
"""

import argparse
import sys
import os
from pathlib import Path

from .core.scanner import Scanner, scan_repository
from .core.model import AgentId
from .core.reporter import Reporter


def main():
    """Main entry point for AgentGuard CLI."""
    parser = argparse.ArgumentParser(
        prog="agentguard",
        description="AI Agent Instruction File Health Check and Governance Tool",
        epilog="AgentGuard helps you ensure your AI agent instruction files are properly loaded and healthy.",
    )

    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Path to repository to scan (default: current directory)",
    )

    parser.add_argument(
        "--agents",
        type=str,
        help="Comma-separated list of agents to check (e.g., 'claude,cursor,codex'). Default: all",
    )

    parser.add_argument(
        "--format",
        "-f",
        choices=["text", "json", "html"],
        default="text",
        help="Output format (default: text)",
    )

    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Write output to file instead of stdout",
    )

    parser.add_argument(
        "--fail-on-critical",
        action="store_true",
        help="Exit with code 1 if any critical issues are found",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 0.1.0",
    )

    args = parser.parse_args()

    # Validate path
    path = Path(args.path).resolve()
    if not path.exists():
        print(f"Error: Path '{path}' does not exist", file=sys.stderr)
        sys.exit(2)
    if not path.is_dir():
        print(f"Error: Path '{path}' is not a directory", file=sys.stderr)
        sys.exit(2)

    # Parse agents
    agents = None
    if args.agents:
        try:
            agents = [AgentId(a.strip()) for a in args.agents.split(",")]
        except ValueError as e:
            print(f"Error: Invalid agent name: {e}", file=sys.stderr)
            sys.exit(2)

    # Scan repository
    try:
        report = scan_repository(str(path), agents)
    except Exception as e:
        print(f"Error scanning repository: {e}", file=sys.stderr)
        sys.exit(2)

    # Generate report
    reporter = Reporter(report)
    output = reporter.render(args.format)

    # Write output
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"Report written to {args.output}")
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(2)
    else:
        print(output)

    # Check for critical issues
    if args.fail_on_critical and report.critical_issues > 0:
        sys.exit(1)

    return 0


if __name__ == "__main__":
    sys.exit(main())