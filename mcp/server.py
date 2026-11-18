"""MCP Server for AgentGuard.

Provides Model Context Protocol integration for AI coding agents.
"""

from mcp.server import Server
from typing import Dict, Any, List
import json

from ..core.scanner import Scanner, scan_repository
from ..core.model import AgentId


class AgentGuardMCP:
    """MCP server implementation for AgentGuard."""

    def __init__(self, root_path: str = "."):
        self.root_path = root_path
        self.server = Server("agentguard")

        self._register_tools()
        self._register_resources()

    def _register_tools(self):
        """Register MCP tools."""

        @self.server.tool()
        async def agentguard_scan(
            path: str = ".",
            agents: str = "all",
            format: str = "text"
        ) -> str:
            """Scan a repository for instruction file issues.

            Args:
                path: Path to repository to scan
                agents: Comma-separated list of agents (or 'all')
                format: Output format (text, json, html)

            Returns:
                Scan results in specified format
            """
            agent_list = None
            if agents != "all":
                agent_list = [AgentId(a.strip()) for a in agents.split(",")]

            report = scan_repository(path, agent_list)
            from ..core.reporter import Reporter
            reporter = Reporter(report)
            return reporter.render(format)

        @self.server.tool()
        async def agentguard_health(
            path: str = ".",
            agent_id: str = None
        ) -> Dict[str, Any]:
            """Get health status of instruction files.

            Args:
                path: Path to repository
                agent_id: Specific agent to check (optional)

            Returns:
                Health status dictionary
            """
            agents = [AgentId(agent_id)] if agent_id else None
            report = scan_repository(path, agents)

            return {
                "summary": report.summary,
                "total_issues": report.total_issues,
                "critical_issues": report.critical_issues,
            }

        @self.server.tool()
        async def agentguard_fix(
            file_path: str,
            issue_type: str = None
        ) -> Dict[str, Any]:
            """Get fix proposal for an instruction file.

            Args:
                file_path: Path to instruction file
                issue_type: Type of issue to fix (optional)

            Returns:
                Fix proposal
            """
            scanner = Scanner(self.root_path)
            scanner.scan()
            proposals = scanner.generate_fix_proposals()

            for proposal in proposals:
                if proposal.file_path == file_path:
                    return {
                        "file_path": proposal.file_path,
                        "issue_type": proposal.issue_type.value,
                        "description": proposal.description,
                        "steps": proposal.steps,
                        "commands": proposal.commands,
                        "risk_level": proposal.risk_level,
                    }

            return {"error": "No fix proposal found for this file"}

        @self.server.tool()
        async def agentguard_agents_list() -> List[str]:
            """List all supported AI coding agents."""
            return [agent.value for agent in AgentId]

    def _register_resources(self):
        """Register MCP resources."""

        @self.server.resource("agentguard://config")
        async def get_config() -> str:
            """Get AgentGuard configuration."""
            return json.dumps({
                "supported_agents": [a.value for a in AgentId],
                "truncate_limit": 32 * 1024,  # 32KiB
                "version": "0.1.0",
            })

        @self.server.resource("agentguard://agents")
        async def get_agents() -> str:
            """Get list of supported agents with descriptions."""
            return json.dumps({
                "claude": {
                    "name": "Claude Code",
                    "primary_files": ["CLAUDE.md", "CLAUDE.local.md"],
                    "load_all_md": True,
                },
                "codex": {
                    "name": "Codex",
                    "primary_files": ["AGENTS.md", "AGENTS.override.md", "AGENTS.local.md"],
                    "truncate_limit": 32 * 1024,
                },
                "cursor": {
                    "name": "Cursor",
                    "primary_files": [".cursor/rules/*.md", ".cursor/*.mdc"],
                    "requires": ".cursor/settings.jsonc",
                },
                "gemini": {
                    "name": "Gemini CLI",
                    "primary_files": ["GEMINI.md"],
                    "requires": "gemini.ini",
                },
            })

    def run(self):
        """Run the MCP server."""
        import asyncio
        asyncio.run(self._server_run())

    async def _server_run(self):
        """Async server runner."""
        from mcp.server import NotificationOptions
        from mcp.server.models import InitializeOptions
        from mcp import stdio_server

        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="agentguard",
                    server_version="0.1.0",
                    capabilities=Server.Capabilities(
                        tools=True,
                        resources=True
                    )
                )
            )


def create_server(root_path: str = ".") -> AgentGuardMCP:
    """Create and configure the MCP server."""
    return AgentGuardMCP(root_path)