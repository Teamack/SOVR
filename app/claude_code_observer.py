"""
Claude Code Observer - Passive learning from Claude's actions.

This module watches Claude Code's development actions and feeds them
to SOVR's learning engine without interfering with Claude's workflow.

Called by hooks (.claude/hooks/post-tool.sh) after each tool invocation.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional
from datetime import datetime


class ClaudeCodeObserver:
    """
    Observes Claude Code operations and learns from them.

    Captures:
    - File reads (what context Claude needs)
    - File writes/edits (what patterns Claude generates)
    - Bash commands (development workflows)
    - Test runs (validation patterns)
    """

    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.sovr = None
        self._initialize_sovr()

    def _initialize_sovr(self):
        """Lazy-load SOVR adapter."""
        try:
            sys.path.insert(0, str(self.project_root))
            from app.claude_code_adapter import LightweightSOVR

            self.sovr = LightweightSOVR(
                project_root=self.project_root,
                quiet=True
            )
        except Exception as e:
            print(f"Warning: Could not initialize SOVR: {e}", file=sys.stderr)
            self.sovr = None

    # ========================================================================
    # OBSERVATION METHODS (called by hooks)
    # ========================================================================

    def on_file_read(self, tool_result: Dict[str, Any]):
        """
        Learn from Claude reading a file.

        Insights:
        - Which files Claude needs for context
        - Reading patterns (e.g., always reads tests after implementation)
        """
        if not self.sovr:
            return

        try:
            file_path = tool_result.get("file_path")
            if not file_path:
                return

            # Log observation
            self.sovr.log_observation(
                event_type="claude_file_read",
                description=f"Claude read {file_path}",
                file_path=file_path,
                metadata={
                    "tool": "Read",
                    "timestamp": datetime.now().isoformat()
                }
            )

        except Exception as e:
            print(f"Error in on_file_read: {e}", file=sys.stderr)

    def on_file_write(self, tool_params: Dict[str, Any], tool_result: Dict[str, Any]):
        """
        Learn from Claude writing a new file.

        Insights:
        - File creation patterns
        - Boilerplate templates
        - Project structure preferences
        """
        if not self.sovr:
            return

        try:
            file_path = tool_params.get("file_path")
            content = tool_params.get("content", "")

            if not file_path:
                return

            # Extract patterns from the generated code
            patterns_detected = self._detect_code_patterns(content)

            self.sovr.log_observation(
                event_type="claude_file_write",
                description=f"Claude created {file_path}",
                file_path=file_path,
                metadata={
                    "tool": "Write",
                    "lines_written": len(content.splitlines()),
                    "patterns_detected": patterns_detected,
                    "timestamp": datetime.now().isoformat()
                }
            )

        except Exception as e:
            print(f"Error in on_file_write: {e}", file=sys.stderr)

    def on_file_edit(self, tool_params: Dict[str, Any], tool_result: Dict[str, Any]):
        """
        Learn from Claude editing a file.

        Insights:
        - Common refactoring patterns
        - Error fix patterns
        - Style preferences
        """
        if not self.sovr:
            return

        try:
            file_path = tool_params.get("file_path")
            old_string = tool_params.get("old_string", "")
            new_string = tool_params.get("new_string", "")

            if not file_path:
                return

            # Analyze the edit
            edit_type = self._classify_edit(old_string, new_string)
            patterns_detected = self._detect_edit_patterns(old_string, new_string)

            self.sovr.log_observation(
                event_type="claude_file_edit",
                description=f"Claude edited {file_path} ({edit_type})",
                file_path=file_path,
                metadata={
                    "tool": "Edit",
                    "edit_type": edit_type,
                    "patterns_detected": patterns_detected,
                    "old_length": len(old_string),
                    "new_length": len(new_string),
                    "timestamp": datetime.now().isoformat()
                }
            )

        except Exception as e:
            print(f"Error in on_file_edit: {e}", file=sys.stderr)

    def on_bash_command(self, tool_params: Dict[str, Any], tool_result: Dict[str, Any]):
        """
        Learn from bash commands Claude runs.

        Insights:
        - Development workflows (test → fix → test)
        - Build patterns
        - Deployment procedures
        """
        if not self.sovr:
            return

        try:
            command = tool_params.get("command", "")
            description = tool_params.get("description", "")
            success = "error" not in tool_result.get("output", "").lower()

            # Classify command type
            command_type = self._classify_bash_command(command)

            self.sovr.log_observation(
                event_type="claude_bash_command",
                description=f"Claude ran: {description or command[:50]}",
                metadata={
                    "tool": "Bash",
                    "command": command,
                    "command_type": command_type,
                    "success": success,
                    "timestamp": datetime.now().isoformat()
                }
            )

            # If it's a test command, track the outcome
            if command_type == "test" and success:
                self._on_test_success(command)

        except Exception as e:
            print(f"Error in on_bash_command: {e}", file=sys.stderr)

    def on_glob_search(self, tool_params: Dict[str, Any], tool_result: Dict[str, Any]):
        """
        Learn from file search patterns.

        Insights:
        - Which files Claude looks for together
        - Common exploration patterns
        """
        if not self.sovr:
            return

        try:
            pattern = tool_params.get("pattern", "")
            files_found = tool_result.get("output", "").splitlines()

            self.sovr.log_observation(
                event_type="claude_glob_search",
                description=f"Claude searched for: {pattern}",
                metadata={
                    "tool": "Glob",
                    "pattern": pattern,
                    "files_found_count": len(files_found),
                    "timestamp": datetime.now().isoformat()
                }
            )

        except Exception as e:
            print(f"Error in on_glob_search: {e}", file=sys.stderr)

    def on_grep_search(self, tool_params: Dict[str, Any], tool_result: Dict[str, Any]):
        """
        Learn from code search patterns.

        Insights:
        - What patterns Claude searches for
        - Common codebase navigation patterns
        """
        if not self.sovr:
            return

        try:
            pattern = tool_params.get("pattern", "")
            output_mode = tool_params.get("output_mode", "files_with_matches")

            self.sovr.log_observation(
                event_type="claude_grep_search",
                description=f"Claude searched code for: {pattern}",
                metadata={
                    "tool": "Grep",
                    "pattern": pattern,
                    "output_mode": output_mode,
                    "timestamp": datetime.now().isoformat()
                }
            )

        except Exception as e:
            print(f"Error in on_grep_search: {e}", file=sys.stderr)

    # ========================================================================
    # PATTERN DETECTION HELPERS
    # ========================================================================

    def _detect_code_patterns(self, content: str) -> list:
        """Detect common patterns in generated code."""
        patterns = []

        # Error handling
        if "try:" in content and "except" in content:
            patterns.append("error_handling")

        # Type hints
        if "def " in content and "->" in content:
            patterns.append("type_hints")

        # Logging
        if "logger." in content or "print(" in content:
            patterns.append("logging")

        # Docstrings
        if '"""' in content or "'''" in content:
            patterns.append("docstrings")

        # Async
        if "async def" in content or "await " in content:
            patterns.append("async")

        # Context managers
        if "with " in content:
            patterns.append("context_manager")

        return patterns

    def _classify_edit(self, old_string: str, new_string: str) -> str:
        """Classify the type of edit."""
        old_lines = old_string.splitlines()
        new_lines = new_string.splitlines()

        # Renaming
        if len(old_lines) == len(new_lines) and len(old_lines) <= 3:
            return "rename"

        # Adding error handling
        if "try:" in new_string and "try:" not in old_string:
            return "add_error_handling"

        # Adding type hints
        if "->" in new_string and "->" not in old_string:
            return "add_type_hints"

        # Refactoring
        if len(new_lines) < len(old_lines) * 0.8:
            return "simplification"

        # Enhancement
        if len(new_lines) > len(old_lines) * 1.2:
            return "enhancement"

        return "modification"

    def _detect_edit_patterns(self, old_string: str, new_string: str) -> list:
        """Detect patterns in edits."""
        patterns = []

        # Added imports
        if "import " in new_string and "import " not in old_string:
            patterns.append("added_import")

        # Added validation
        if ("if not" in new_string or "assert" in new_string) and \
           "if not" not in old_string and "assert" not in old_string:
            patterns.append("added_validation")

        # Added documentation
        if ('"""' in new_string or "'''" in new_string) and \
           '"""' not in old_string and "'''" not in old_string:
            patterns.append("added_docs")

        return patterns

    def _classify_bash_command(self, command: str) -> str:
        """Classify bash command type."""
        command_lower = command.lower()

        if any(test_cmd in command_lower for test_cmd in ["pytest", "python -m pytest", "unittest"]):
            return "test"
        elif "git " in command_lower:
            return "git"
        elif any(build_cmd in command_lower for build_cmd in ["npm build", "pip install", "make"]):
            return "build"
        elif "python " in command_lower or "python3 " in command_lower:
            return "run_python"
        else:
            return "other"

    def _on_test_success(self, command: str):
        """Handle successful test runs."""
        try:
            self.sovr.log_observation(
                event_type="test_success",
                description=f"Tests passed: {command}",
                metadata={
                    "command": command,
                    "timestamp": datetime.now().isoformat()
                }
            )
        except Exception:
            pass

    # ========================================================================
    # MAIN ENTRY POINT (called by hook)
    # ========================================================================

    @staticmethod
    def observe_tool_call(
        project_root: Path,
        tool_name: str,
        tool_params: Dict[str, Any],
        tool_result: Dict[str, Any]
    ):
        """
        Main entry point called by post-tool hook.

        Args:
            project_root: Path to project root
            tool_name: Name of tool that was called (Read, Write, Edit, Bash, etc.)
            tool_params: Parameters passed to the tool
            tool_result: Result returned by the tool
        """
        observer = ClaudeCodeObserver(project_root=project_root)

        # Dispatch to appropriate handler
        handlers = {
            "Read": observer.on_file_read,
            "Write": observer.on_file_write,
            "Edit": observer.on_file_edit,
            "Bash": observer.on_bash_command,
            "Glob": observer.on_glob_search,
            "Grep": observer.on_grep_search,
        }

        handler = handlers.get(tool_name)
        if handler:
            try:
                # Some handlers need both params and result
                if tool_name in ["Write", "Edit", "Bash", "Glob", "Grep"]:
                    handler(tool_params, tool_result)
                else:
                    handler(tool_result)
            except Exception as e:
                print(f"Error in observer handler: {e}", file=sys.stderr)


def main():
    """CLI entry point for hook invocation."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Observe Claude Code tool calls for learning"
    )
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--tool", required=True, help="Tool name")
    parser.add_argument("--params", type=json.loads, default={})
    parser.add_argument("--result", type=json.loads, default={})

    args = parser.parse_args()

    ClaudeCodeObserver.observe_tool_call(
        project_root=args.project_root,
        tool_name=args.tool,
        tool_params=args.params,
        tool_result=args.result
    )


if __name__ == "__main__":
    main()
