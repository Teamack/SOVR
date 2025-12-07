"""
Tests for sovr_core.sandbox module.

Security-critical tests for code execution sandbox.
"""

import pytest
import os
import sys
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from sovr_core.sandbox import SecureSandbox


class TestSecureSandbox:
    """Test SecureSandbox class."""

    @pytest.fixture
    def sandbox(self, tmp_path):
        """Create a fresh SecureSandbox instance."""
        return SecureSandbox(tmp_path)

    def test_simple_execution(self, sandbox):
        """Basic code execution should work."""
        result = sandbox.execute("print('hello world')")

        assert result["success"]
        assert "hello world" in result["stdout"]
        assert result["return_code"] == 0

    def test_execution_with_output(self, sandbox):
        """Should capture stdout correctly."""
        code = """
for i in range(3):
    print(f"Line {i}")
"""
        result = sandbox.execute(code)

        assert result["success"]
        assert "Line 0" in result["stdout"]
        assert "Line 1" in result["stdout"]
        assert "Line 2" in result["stdout"]

    def test_execution_with_stderr(self, sandbox):
        """Should capture stderr correctly."""
        code = """
import sys
print("error message", file=sys.stderr)
"""
        result = sandbox.execute(code)

        assert result["success"]  # Non-zero exit would make success=False
        assert "error message" in result["stderr"]

    def test_syntax_error_execution(self, sandbox):
        """Code with syntax errors should fail."""
        result = sandbox.execute("def broken(")

        assert not result["success"]
        assert result["return_code"] != 0

    def test_runtime_error_execution(self, sandbox):
        """Code with runtime errors should fail."""
        result = sandbox.execute("raise ValueError('test error')")

        assert not result["success"]
        assert result["return_code"] != 0
        assert "ValueError" in result["stderr"]

    def test_timeout_enforcement(self, sandbox):
        """Long-running code should be terminated."""
        code = """
import time
while True:
    time.sleep(0.1)
"""
        result = sandbox.execute(code, timeout=2)

        assert not result["success"]
        assert "timeout" in result.get("error", "").lower()

    def test_execution_time_tracking(self, sandbox):
        """Should track execution time."""
        code = """
import time
time.sleep(0.5)
print("done")
"""
        result = sandbox.execute(code)

        assert result["success"]
        assert result["execution_time"] >= 0.5

    def test_execution_count(self, sandbox):
        """Should track execution count."""
        assert sandbox.execution_count == 0

        sandbox.execute("print('test1')")
        assert sandbox.execution_count == 1

        sandbox.execute("print('test2')")
        assert sandbox.execution_count == 2

    def test_validate_code_valid(self, sandbox):
        """Valid code should pass validation."""
        code = """
def hello():
    print("Hello, World!")

hello()
"""
        result = sandbox.validate_code(code)

        assert result["valid"]
        assert len(result["errors"]) == 0

    def test_validate_code_invalid(self, sandbox):
        """Invalid code should fail validation."""
        result = sandbox.validate_code("def broken(")

        assert not result["valid"]
        assert len(result["errors"]) > 0

    def test_validate_code_unsupported_language(self, sandbox):
        """Unsupported languages should fail validation."""
        result = sandbox.validate_code("console.log('test')", language="javascript")

        assert not result["valid"]
        assert "Unsupported" in result["errors"][0]

    def test_unsupported_language_execution(self, sandbox):
        """Execution of unsupported languages should fail."""
        result = sandbox.execute("console.log('test')", language="javascript")

        assert not result["success"]
        assert "Unsupported" in result.get("error", "")

    def test_output_truncation(self, sandbox):
        """Large output should be truncated."""
        code = """
for i in range(100000):
    print(f"Line {i}: " + "x" * 100)
"""
        result = sandbox.execute(code, timeout=30)

        # Output should be truncated to MAX_OUTPUT_SIZE
        assert len(result.get("stdout", "")) <= sandbox.MAX_OUTPUT_SIZE + 100

    def test_environment_isolation(self, sandbox):
        """Sandbox should have isolated environment."""
        code = """
import os
print(os.environ.get('SOVR_SANDBOX', 'not set'))
"""
        result = sandbox.execute(code)

        assert result["success"]
        assert "1" in result["stdout"]  # SOVR_SANDBOX=1

    def test_sensitive_env_removal(self, sandbox):
        """Sensitive environment variables should be removed."""
        # Set a test API key
        os.environ["TEST_API_KEY"] = "secret"

        code = """
import os
print(os.environ.get('TEST_API_KEY', 'not found'))
"""
        result = sandbox.execute(code)

        # Clean up
        del os.environ["TEST_API_KEY"]

        assert result["success"]
        assert "not found" in result["stdout"]


class TestSecureSandboxIsolation:
    """Test sandbox isolation properties."""

    @pytest.fixture
    def sandbox(self, tmp_path):
        return SecureSandbox(tmp_path)

    def test_temp_files_cleaned_up(self, sandbox, tmp_path):
        """Temporary files should be cleaned up after execution."""
        code = """
with open("test_file.txt", "w") as f:
    f.write("test content")
"""
        sandbox.execute(code)

        # No stray files should remain in tmp_path from sandbox
        # (sandbox uses its own temp directory)
        sandbox_files = list(tmp_path.glob("sovr_sandbox_*"))
        assert len(sandbox_files) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
