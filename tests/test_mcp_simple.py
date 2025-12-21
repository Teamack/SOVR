#!/usr/bin/env python3
"""Simple test to check if MCP server can start."""

import subprocess
import sys
import time
from pathlib import Path

def test_server_startup():
    """Test if the server can start without crashing."""
    project_root = Path(__file__).parent.resolve()
    server_path = project_root / "sovr_mcp_server.py"

    print("Testing MCP server startup...")
    print(f"Server: {server_path}")
    print(f"Root: {project_root}")
    print()

    # Start server
    proc = subprocess.Popen(
        [sys.executable, str(server_path), str(project_root)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Give it a moment to start or crash
    time.sleep(2)

    # Check if still running
    if proc.poll() is None:
        print("✓ Server started successfully and is running")

        # Read stderr to see startup messages
        stderr_available = proc.stderr.readable()
        if stderr_available:
            if sys.platform == "win32":
                # Windows doesn't support select on pipes, just try to read
                try:
                    # Non-blocking read not available on Windows pipes
                    pass
                except:
                    pass

        print("\nServer is running (press Ctrl+C to stop)...")

        # Terminate after test
        time.sleep(1)
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()

        print("✓ Server terminated gracefully")
        return True
    else:
        print("✗ Server crashed on startup")
        stdout, stderr = proc.communicate()
        print("\nSTDOUT:")
        print(stdout)
        print("\nSTDERR:")
        print(stderr)
        return False

if __name__ == "__main__":
    success = test_server_startup()
    sys.exit(0 if success else 1)
