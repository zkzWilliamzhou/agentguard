"""Reporter module for AgentGuard.

Generates various report formats for health analysis.
"""

import json
from typing import Dict, List, Optional, Any
from datetime import datetime

from .model import HealthReport, FileHealth, HealthStatus, Issue


class Reporter:
    """Generates reports for instruction file health analysis."""

    def __init__(self, report: HealthReport):
        self.report = report

    def to_text(self) -> str:
        """Generate text report."""
        lines = []
        lines.append("=" * 60)
        lines.append("AgentGuard - AI Agent Instruction File Health Report")
        lines.append(f"Scan Time: {datetime.now().isoformat()}")
        lines.append(f"Repository: {self.report.root}")
        lines.append("=" * 60)
        lines.append("")

        # Summary
        lines.append("SUMMARY")
        lines.append("-" * 40)
        for status, count in self.report.summary.items():
            lines.append(f"  {status.upper():12} {count:4}")
        lines.append(f"  TOTAL ISSUES   {self.report.total_issues:4}")
        lines.append("")

        # File details
        lines.append("FILE ANALYSIS")
        lines.append("-" * 40)

        for file_health in self.report.files:
            status_icon = {
                HealthStatus.HEALTHY: "✓",
                HealthStatus.WARNING: "⚠",
                HealthStatus.CRITICAL: "✗",
                HealthStatus.UNKNOWN: "?",
            }.get(file_health.status, "?")

            lines.append(f"\n{status_icon} {file_health.path}")
            lines.append(f"  Status: {file_health.status.value}")
            lines.append(f"  Confidence: {file_health.confidence}")

            if file_health.healthy_agents:
                lines.append(f"  Healthy Agents: {', '.join(file_health.healthy_agents)}")

            if file_health.problematic_agents:
                lines.append(f"  Problematic Agents: {', '.join(file_health.problematic_agents)}")

            if file_health.issues:
                lines.append("  Issues:")
                for issue in file_health.issues:
                    lines.append(f"    [{issue.severity.upper()}] {issue.message}")
                    lines.append(f"      → {issue.fix_suggestion}")

            if file_health.suggestions:
                lines.append("  Suggestions:")
                for suggestion in file_health.suggestions:
                    lines.append(f"    - {suggestion}")

        lines.append("")
        lines.append("=" * 60)
        return "\n".join(lines)

    def to_json(self) -> str:
        """Generate JSON report."""
        data = {
            "generated_at": datetime.now().isoformat(),
            "root": self.report.root,
            "summary": self.report.summary,
            "total_issues": self.report.total_issues,
            "critical_issues": self.report.critical_issues,
            "files": [
                {
                    "path": f.path,
                    "status": f.status.value,
                    "confidence": f.confidence,
                    "issues": [
                        {
                            "type": i.issue_type.value,
                            "severity": i.severity,
                            "message": i.message,
                            "fix_suggestion": i.fix_suggestion,
                            "confidence": i.confidence,
                        }
                        for i in f.issues
                    ],
                    "healthy_agents": f.healthy_agents,
                    "problematic_agents": f.problematic_agents,
                    "suggestions": f.suggestions,
                }
                for f in self.report.files
            ],
        }
        return json.dumps(data, indent=2, ensure_ascii=False)

    def to_html(self) -> str:
        """Generate self-contained HTML report."""
        html_parts = [
            "<!DOCTYPE html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="UTF-8">',
            "<title>AgentGuard Health Report</title>",
            "<style>",
            self._get_styles(),
            "</style>",
            "</head>",
            "<body>",
            f"<h1>AgentGuard - AI Agent Instruction File Health Report</h1>",
            f"<p><strong>Scan Time:</strong> {datetime.now().isoformat()}</p>",
            f"<p><strong>Repository:</strong> {self.report.root}</p>",
            self._generate_summary_section(),
            self._generate_files_section(),
            "</body>",
            "</html>",
        ]
        return "\n".join(html_parts)

    def _get_styles(self) -> str:
        """Get CSS styles for HTML report."""
        return """
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                max-width: 900px;
                margin: 0 auto;
                padding: 20px;
                background: #f5f5f5;
                color: #333;
            }
            h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
            h2 { color: #34495e; margin-top: 30px; }
            .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin: 20px 0; }
            .stat-box { background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); text-align: center; }
            .stat-number { font-size: 2em; font-weight: bold; }
            .stat-label { color: #7f8c8d; font-size: 0.9em; }
            .file-card { background: white; margin: 15px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); overflow: hidden; }
            .file-header { padding: 15px; cursor: pointer; }
            .file-title { margin: 0 0 5px 0; display: flex; align-items: center; gap: 10px; }
            .status-healthy { background: #27ae60; color: white; padding: 2px 10px; border-radius: 12px; font-size: 0.8em; }
            .status-warning { background: #f39c12; color: white; padding: 2px 10px; border-radius: 12px; font-size: 0.8em; }
            .status-critical { background: #e74c3c; color: white; padding: 2px 10px; border-radius: 12px; font-size: 0.8em; }
            .status-unknown { background: #95a5a6; color: white; padding: 2px 10px; border-radius: 12px; font-size: 0.8em; }
            .issue { background: #f8f9fa; padding: 10px 15px; margin: 5px 0; border-left: 4px solid #e74c3c; }
            .issue.severity-high { border-left-color: #e74c3c; }
            .issue.severity-medium { border-left-color: #f39c12; }
            .issue.severity-low { border-left-color: #3498db; }
            .suggestion { background: #e8f6ff; padding: 10px 15px; margin: 5px 0; border-radius: 4px; }
        """

    def _generate_summary_section(self) -> str:
        """Generate HTML summary section."""
        status_colors = {
            HealthStatus.HEALTHY: "#27ae60",
            HealthStatus.WARNING: "#f39c12",
            HealthStatus.CRITICAL: "#e74c3c",
            HealthStatus.UNKNOWN: "#95a5a6",
        }

        boxes = []
        for status, count in self.report.summary.items():
            color = status_colors.get(status, "#95a5a6")
            boxes.append(f"""
                <div class="stat-box">
                    <div class="stat-number" style="color: {color}">{count}</div>
                    <div class="stat-label">{status.upper()}</div>
                </div>
            """)

        return f'<div class="summary">{" ".join(boxes)}</div>'

    def _generate_files_section(self) -> str:
        """Generate HTML files section."""
        files_html = []

        for file_health in self.report.files:
            status_class = file_health.status.value.lower()
            status_color = {
                "healthy": "#27ae60",
                "warning": "#f39c12",
                "critical": "#e74c3c",
                "unknown": "#95a5a6",
            }.get(file_health.status.value.lower(), "#95a5a6")

            issues_html = ""
            for issue in file_health.issues:
                issues_html += f"""
                    <div class="issue severity-{issue.severity}">
                        <strong>[{issue.severity.upper()}]</strong> {issue.message}<br>
                        <em>Fix:</em> {issue.fix_suggestion}
                    </div>
                """

            suggestions_html = ""
            for suggestion in file_health.suggestions:
                suggestions_html += f'<div class="suggestion">• {suggestion}</div>'

            files_html.append(f"""
                <div class="file-card">
                    <div class="file-header">
                        <h3 class="file-title">
                            <span class="status-{status_class}">{file_health.path}</span>
                        </h3>
                        <p><strong>Status:</strong> {file_health.status.value} | 
                           <strong>Confidence:</strong> {file_health.confidence}</p>
                        {f'<p><strong>Healthy Agents:</strong> {", ".join(file_health.healthy_agents)}</p>' if file_health.healthy_agents else ''}
                    </div>
                    {issues_html}
                    {suggestions_html if suggestions_html else ''}
                </div>
            """)

        return f'<h2>FILE ANALYSIS</h2>{" ".join(files_html)}'

    def render(self, format: str = "text") -> str:
        """Render report in specified format."""
        renderers = {
            "text": self.to_text,
            "json": self.to_json,
            "html": self.to_html,
        }
        renderer = renderers.get(format, self.to_text)
        return renderer()