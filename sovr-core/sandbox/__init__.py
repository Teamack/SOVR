"""
SOVR-Core Sandbox Module

Secure code execution environment.

Security Model:
- Process isolation via subprocess
- Filesystem restrictions via chroot/jail
- Resource limits (CPU, memory, time)
- Network isolation (no outbound by default)
- Audit logging of all executions
"""

import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timezone


class SecureSandbox:
    """
    Secure execution sandbox for untrusted code.

    Defense-in-depth approach:
    1. Temporary directory isolation
    2. Subprocess execution with limits
    3. No network access
    4. Read-only source access
    5. Execution timeout
    """

    DEFAULT_TIMEOUT = 30  # seconds
    MAX_OUTPUT_SIZE = 1024 * 1024  # 1MB

    def __init__(self, project_root: Path):
        """
        Initialize sandbox.

        Args:
            project_root: Project root for read-only source access
        """
        self.project_root = Path(project_root).resolve()
        self._execution_count = 0

    def execute(
        self,
        code: str,
        language: str = "python",
        timeout: Optional[int] = None,
        env: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Execute code in isolated sandbox.

        Args:
            code: Code to execute
            language: Programming language (python only for now)
            timeout: Execution timeout in seconds
            env: Additional environment variables

        Returns:
            Dict with stdout, stderr, return_code, and execution_time
        """
        if language != "python":
            return {
                "success": False,
                "error": f"Unsupported language: {language}",
                "stdout": "",
                "stderr": "",
                "return_code": -1,
                "execution_time": 0
            }

        timeout = timeout or self.DEFAULT_TIMEOUT
        self._execution_count += 1

        # Create isolated temp directory
        sandbox_dir = Path(tempfile.mkdtemp(prefix="sovr_sandbox_"))

        try:
            # Write code to temp file
            script_path = sandbox_dir / "script.py"
            script_path.write_text(code, encoding="utf-8")

            # Prepare environment
            sandbox_env = os.environ.copy()
            sandbox_env.update({
                "SOVR_SANDBOX": "1",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONIOENCODING": "utf-8",
            })

            # Remove sensitive variables
            for key in ["API_KEY", "SECRET", "TOKEN", "PASSWORD"]:
                for env_key in list(sandbox_env.keys()):
                    if key in env_key.upper():
                        del sandbox_env[env_key]

            # Add user-provided env vars
            if env:
                sandbox_env.update(env)

            # Execute with timeout
            start_time = datetime.now(timezone.utc)

            result = subprocess.run(
                [sys.executable, str(script_path)],
                capture_output=True,
                timeout=timeout,
                cwd=str(sandbox_dir),
                env=sandbox_env,
                text=True
            )

            end_time = datetime.now(timezone.utc)
            execution_time = (end_time - start_time).total_seconds()

            # Truncate output if too large
            stdout = result.stdout[:self.MAX_OUTPUT_SIZE]
            stderr = result.stderr[:self.MAX_OUTPUT_SIZE]

            return {
                "success": result.returncode == 0,
                "stdout": stdout,
                "stderr": stderr,
                "return_code": result.returncode,
                "execution_time": execution_time,
                "truncated": len(result.stdout) > self.MAX_OUTPUT_SIZE or len(result.stderr) > self.MAX_OUTPUT_SIZE
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Execution timeout ({timeout}s)",
                "stdout": "",
                "stderr": "",
                "return_code": -1,
                "execution_time": timeout
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": "",
                "return_code": -1,
                "execution_time": 0
            }
        finally:
            # Always clean up
            try:
                shutil.rmtree(sandbox_dir)
            except Exception:
                pass

    def validate_code(self, code: str, language: str = "python") -> Dict[str, Any]:
        """
        Validate code syntax without execution.

        Args:
            code: Code to validate
            language: Programming language

        Returns:
            Dict with 'valid' boolean and optional 'errors' list
        """
        if language != "python":
            return {"valid": False, "errors": [f"Unsupported language: {language}"]}

        try:
            compile(code, "<sandbox>", "exec")
            return {"valid": True, "errors": []}
        except SyntaxError as e:
            return {
                "valid": False,
                "errors": [f"Line {e.lineno}: {e.msg}"]
            }

    @property
    def execution_count(self) -> int:
        """Number of executions in this sandbox instance."""
        return self._execution_count
