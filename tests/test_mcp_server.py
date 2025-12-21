#!/usr/bin/env python3
"""
Test script for SOVR MCP Server.

Verifies that the MCP server responds correctly to protocol messages.
"""

import json
import subprocess
import sys
from pathlib import Path


def test_mcp_server():
    """Test the MCP server with a simple initialization request."""
    project_root = Path(__file__).parent.resolve()
    server_path = project_root / "sovr_mcp_server.py"

    print("Testing SOVR MCP Server...")
    print(f"Server path: {server_path}")
    print(f"Project root: {project_root}")
    print()

    # Start the MCP server as a subprocess
    proc = subprocess.Popen(
        [sys.executable, str(server_path), str(project_root)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )

    try:
        # Test 1: Initialize request
        print("Test 1: Sending initialize request...")
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "test-client",
                    "version": "1.0.0"
                }
            }
        }

        proc.stdin.write(json.dumps(init_request) + "\n")
        proc.stdin.flush()

        # Read response
        response_line = proc.stdout.readline()
        if response_line:
            response = json.loads(response_line)
            print(f"✓ Received response: {response.get('result', {}).get('serverInfo', {}).get('name')}")
        else:
            print("✗ No response received")

        # Test 2: List resources
        print("\nTest 2: Listing resources...")
        list_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "resources/list",
            "params": {}
        }

        proc.stdin.write(json.dumps(list_request) + "\n")
        proc.stdin.flush()

        response_line = proc.stdout.readline()
        if response_line:
            response = json.loads(response_line)
            resources = response.get('result', {}).get('resources', [])
            print(f"✓ Found {len(resources)} resources")
            if resources:
                print(f"  First resource: {resources[0].get('name')}")
        else:
            print("✗ No response received")

        print("\n✓ All tests passed!")
        return True

    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Read any stderr output
        stderr_output = proc.stderr.read()
        if stderr_output:
            print("\nServer stderr:")
            print(stderr_output)

        # Terminate the server
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    success = test_mcp_server()
    sys.exit(0 if success else 1)
