#!/usr/bin/env python3
"""
SOVR MCP Server - Model Context Protocol server for Claude Code integration.

Exposes SOVR's learned patterns, project memory, and context as MCP resources,
tools, and prompts that Claude Code can access during development sessions.
"""

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Import official MCP SDK
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Resource, Tool, TextContent, Prompt, PromptMessage

# Initialize MCP server
server = Server("sovr-learning")

# Global SOVR adapter
sovr_adapter = None
project_root = None


def _initialize_sovr(root_path: Path):
    """Initialize lightweight SOVR adapter."""
    global sovr_adapter, project_root

    project_root = root_path

    try:
        # Add project root to path
        sys.path.insert(0, str(project_root))

        from app.claude_code_adapter import LightweightSOVR
        sovr_adapter = LightweightSOVR(project_root=project_root)
    except ImportError as e:
        print(f"Warning: Could not initialize SOVR adapter: {e}", file=sys.stderr)
        sovr_adapter = None


# ============================================================================
# RESOURCES - Expose learned patterns and decisions
# ============================================================================

@server.list_resources()
async def list_resources() -> List[Resource]:
    """List available learned resources."""
    if not sovr_adapter:
        return []

    try:
        patterns = sovr_adapter.get_learned_patterns(limit=50)
        decisions = sovr_adapter.get_architectural_decisions(limit=20)

        resources = []

        # Learned patterns as resources
        for pattern in patterns:
            resources.append(Resource(
                uri=f"sovr://patterns/{pattern['pattern_id']}",
                name=f"Pattern: {pattern['context']}",
                description=f"Learned pattern with {pattern['frequency']} occurrences, {pattern['confidence']:.0%} confidence",
                mimeType="text/markdown"
            ))

        # Architectural decisions as resources
        for decision in decisions:
            resources.append(Resource(
                uri=f"sovr://decisions/{decision['decision_id']}",
                name=f"Decision: {decision['title']}",
                description=f"Architectural decision made on {decision['timestamp']}",
                mimeType="text/markdown"
            ))

        # Project summary
        resources.append(Resource(
            uri="sovr://project/summary",
            name="Project Summary",
            description="High-level architectural understanding and conventions",
            mimeType="text/markdown"
        ))

        return resources

    except Exception as e:
        print(f"Error listing resources: {e}", file=sys.stderr)
        return []


@server.read_resource()
async def read_resource(uri: str) -> str:
    """Read a specific resource."""
    if not sovr_adapter:
        return ""

    try:
        if uri.startswith("sovr://patterns/"):
            pattern_id = uri.split("/")[-1]
            pattern = sovr_adapter.get_pattern_by_id(pattern_id)
            return _format_pattern_markdown(pattern)

        elif uri.startswith("sovr://decisions/"):
            decision_id = uri.split("/")[-1]
            decision = sovr_adapter.get_decision_by_id(decision_id)
            return _format_decision_markdown(decision)

        elif uri == "sovr://project/summary":
            return sovr_adapter.get_project_summary()

        else:
            return "Resource not found"

    except Exception as e:
        print(f"Error reading resource: {e}", file=sys.stderr)
        return f"Error: {str(e)}"


# ============================================================================
# TOOLS - Query and learn from SOVR
# ============================================================================

@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available SOVR tools."""
    return [
        Tool(
            name="query_learned_patterns",
            description="Query SOVR's learned patterns relevant to a specific file or context",
            inputSchema={
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "File path to query patterns for"
                    },
                    "context": {
                        "type": "string",
                        "description": "Additional context (e.g., 'error handling', 'authentication')"
                    },
                    "limit": {
                        "type": "number",
                        "description": "Maximum number of patterns to return",
                        "default": 5
                    }
                }
            }
        ),
        Tool(
            name="log_observation",
            description="Log an observation for SOVR to learn from (passive learning)",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_type": {
                        "type": "string",
                        "description": "Type of event (e.g., 'file_edit', 'test_run', 'error_fix')"
                    },
                    "file_path": {
                        "type": "string",
                        "description": "File involved in the observation"
                    },
                    "description": {
                        "type": "string",
                        "description": "Human-readable description of what happened"
                    },
                    "metadata": {
                        "type": "object",
                        "description": "Additional structured data"
                    }
                },
                "required": ["event_type", "description"]
            }
        ),
        Tool(
            name="get_similar_past_fixes",
            description="Find similar issues that were fixed in the past",
            inputSchema={
                "type": "object",
                "properties": {
                    "error_message": {
                        "type": "string",
                        "description": "Error message or issue description"
                    },
                    "file_path": {
                        "type": "string",
                        "description": "Optional file path for context"
                    }
                },
                "required": ["error_message"]
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Call a SOVR tool."""
    if not sovr_adapter:
        return [TextContent(type="text", text="SOVR adapter not initialized")]

    try:
        if name == "query_learned_patterns":
            result = sovr_adapter.query_patterns(
                file_path=arguments.get("file_path"),
                context=arguments.get("context"),
                limit=arguments.get("limit", 5)
            )
            text = _format_patterns_list(result)

        elif name == "log_observation":
            sovr_adapter.log_observation(
                event_type=arguments.get("event_type"),
                file_path=arguments.get("file_path"),
                description=arguments.get("description"),
                metadata=arguments.get("metadata", {})
            )
            text = "Observation logged successfully"

        elif name == "get_similar_past_fixes":
            result = sovr_adapter.get_similar_fixes(
                error_message=arguments.get("error_message"),
                file_path=arguments.get("file_path")
            )
            text = _format_similar_fixes(result)

        else:
            text = f"Unknown tool: {name}"

        return [TextContent(type="text", text=text)]

    except Exception as e:
        return [TextContent(type="text", text=f"Error calling tool: {str(e)}")]


# ============================================================================
# PROMPTS - Context injection for Claude Code
# ============================================================================

@server.list_prompts()
async def list_prompts() -> List[Prompt]:
    """List available prompts with learned context."""
    return [
        Prompt(
            name="sovr_context",
            description="Inject SOVR's learned context about the current project",
            arguments=[
                {
                    "name": "focus_area",
                    "description": "Optional focus area (e.g., 'authentication', 'database')",
                    "required": False
                }
            ]
        ),
        Prompt(
            name="sovr_conventions",
            description="Project-specific conventions and patterns learned by SOVR",
            arguments=[]
        )
    ]


@server.get_prompt()
async def get_prompt(name: str, arguments: Optional[Dict[str, str]] = None) -> Prompt:
    """Get a specific prompt with learned context."""
    if not sovr_adapter:
        return Prompt(
            name=name,
            description="SOVR adapter not initialized",
            messages=[]
        )

    try:
        if name == "sovr_context":
            focus_area = arguments.get("focus_area") if arguments else None
            content = sovr_adapter.build_context_prompt(focus_area)

        elif name == "sovr_conventions":
            content = sovr_adapter.get_conventions_prompt()

        else:
            content = f"Unknown prompt: {name}"

        return Prompt(
            name=name,
            description="Learned context from SOVR",
            messages=[
                PromptMessage(
                    role="user",
                    content=TextContent(type="text", text=content)
                )
            ]
        )

    except Exception as e:
        return Prompt(
            name=name,
            description=f"Error: {str(e)}",
            messages=[]
        )


# ============================================================================
# HELPER FUNCTIONS - Formatting
# ============================================================================

def _format_pattern_markdown(pattern: Dict[str, Any]) -> str:
    """Format a pattern as markdown."""
    if not pattern:
        return "Pattern not found"

    md = f"# Pattern: {pattern.get('context', 'Unknown')}\n\n"
    md += f"**Confidence:** {pattern.get('confidence', 0):.0%}\n"
    md += f"**Frequency:** {pattern.get('frequency', 0)} occurrences\n\n"

    if pattern.get('description'):
        md += f"## Description\n{pattern['description']}\n\n"

    if pattern.get('example'):
        md += f"## Example\n```python\n{pattern['example']}\n```\n\n"

    return md


def _format_decision_markdown(decision: Dict[str, Any]) -> str:
    """Format an architectural decision as markdown."""
    if not decision:
        return "Decision not found"

    md = f"# {decision.get('title', 'Architectural Decision')}\n\n"
    md += f"**Made on:** {decision.get('timestamp', 'Unknown')}\n\n"

    if decision.get('context'):
        md += f"## Context\n{decision['context']}\n\n"

    if decision.get('decision'):
        md += f"## Decision\n{decision['decision']}\n\n"

    if decision.get('rationale'):
        md += f"## Rationale\n{decision['rationale']}\n\n"

    return md


def _format_patterns_list(patterns: List[Dict[str, Any]]) -> str:
    """Format a list of patterns as text."""
    if not patterns:
        return "No relevant patterns found"

    result = "# Relevant Learned Patterns\n\n"
    for i, pattern in enumerate(patterns, 1):
        result += f"## {i}. {pattern.get('context', 'Unknown')}\n"
        result += f"   - Confidence: {pattern.get('confidence', 0):.0%}\n"
        result += f"   - Used {pattern.get('frequency', 0)} times\n"
        if pattern.get('description'):
            result += f"   - {pattern['description']}\n"
        result += "\n"

    return result


def _format_similar_fixes(fixes: List[Dict[str, Any]]) -> str:
    """Format similar past fixes as text."""
    if not fixes:
        return "No similar past fixes found"

    result = "# Similar Past Fixes\n\n"
    for i, fix in enumerate(fixes, 1):
        result += f"## {i}. {fix.get('description', 'Unknown')}\n"
        result += f"   - File: {fix.get('file_path', 'Unknown')}\n"
        result += f"   - Timestamp: {fix.get('timestamp', 'Unknown')}\n"
        if fix.get('solution'):
            result += f"   - Solution: {fix['solution']}\n"
        result += "\n"

    return result


# ============================================================================
# MAIN - Server startup
# ============================================================================

async def main():
    """Run the MCP server using official SDK."""
    # Determine project root from environment or cwd
    root_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()

    # Auto-detect SOVR root
    if (root_path / "app").exists():
        # We're in the SOVR root
        pass
    elif (root_path.parent / "app").exists():
        # We're in a subdirectory
        root_path = root_path.parent

    # Initialize SOVR adapter
    _initialize_sovr(root_path)

    print(f"SOVR MCP Server started", file=sys.stderr)
    print(f"Project root: {root_path}", file=sys.stderr)
    print(f"Adapter initialized: {sovr_adapter is not None}", file=sys.stderr)

    # Run server using stdio transport (simplified API)
    async with stdio_server() as streams:
        await server.run(
            streams[0],
            streams[1],
            server.create_initialization_options()
        )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nSOVR MCP Server stopped", file=sys.stderr)
