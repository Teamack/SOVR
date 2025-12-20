#!/usr/bin/env python3
"""
Verify SOVR MCP Server installation for Claude Code.

Quick diagnostic script to check if everything is configured correctly.
"""

import json
import sys
from pathlib import Path


def verify_installation():
    """Run installation verification checks."""
    print("=" * 70)
    print("SOVR MCP Server - Installation Verification")
    print("=" * 70)
    print()

    project_root = Path(__file__).parent.resolve()
    all_good = True

    # Check 1: MCP package installed
    print("1. Checking MCP SDK installation...")
    try:
        import mcp
        from mcp.server import Server
        # Try to get version, but don't fail if not available
        try:
            version = mcp.__version__
            print(f"   ✓ MCP SDK version {version} installed")
        except AttributeError:
            print(f"   ✓ MCP SDK installed")
    except ImportError as e:
        print(f"   ✗ MCP SDK not installed: {e}")
        print("   → Run: pip install mcp")
        all_good = False

    # Check 2: Server file exists
    print("\n2. Checking MCP server file...")
    server_file = project_root / "sovr_mcp_server.py"
    if server_file.exists():
        print(f"   ✓ Server file exists: {server_file}")
    else:
        print(f"   ✗ Server file missing: {server_file}")
        all_good = False

    # Check 3: SOVR adapter exists
    print("\n3. Checking SOVR adapter...")
    adapter_file = project_root / "app" / "claude_code_adapter.py"
    if adapter_file.exists():
        print(f"   ✓ Adapter file exists: {adapter_file}")
    else:
        print(f"   ✗ Adapter file missing: {adapter_file}")
        all_good = False

    # Check 4: Settings file configuration
    print("\n4. Checking Claude Code settings...")
    settings_file = project_root / ".claude" / "settings.local.json"
    if settings_file.exists():
        try:
            with open(settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)

            if "mcpServers" in settings and "sovr-learning" in settings["mcpServers"]:
                mcp_config = settings["mcpServers"]["sovr-learning"]
                print(f"   ✓ MCP server configured in settings")
                print(f"     Command: {mcp_config.get('command')}")
                print(f"     Args: {mcp_config.get('args', [])}")
            else:
                print(f"   ✗ MCP server not configured in settings")
                print(f"   → Run: python install_claude_code_extension.py")
                all_good = False
        except Exception as e:
            print(f"   ✗ Error reading settings: {e}")
            all_good = False
    else:
        print(f"   ✗ Settings file missing: {settings_file}")
        print(f"   → Run: python install_claude_code_extension.py")
        all_good = False

    # Check 5: .devforge directory
    print("\n5. Checking memory storage...")
    devforge_dir = project_root / ".devforge"
    if devforge_dir.exists():
        print(f"   ✓ Memory directory exists: {devforge_dir}")
        subdirs = ["events", "claude_code_observations", "semantic_cache"]
        for subdir in subdirs:
            if (devforge_dir / subdir).exists():
                print(f"     ✓ {subdir}/")
            else:
                print(f"     ✗ {subdir}/ missing")
    else:
        print(f"   ✗ Memory directory missing: {devforge_dir}")
        print(f"   → Run: python install_claude_code_extension.py")
        all_good = False

    # Check 6: Test server startup
    print("\n6. Testing server startup...")
    try:
        import subprocess
        result = subprocess.run(
            [sys.executable, str(server_file), str(project_root)],
            capture_output=True,
            text=True,
            timeout=2
        )
        stderr = result.stderr
        if "SOVR MCP Server started" in stderr:
            print(f"   ✓ Server starts successfully")
        else:
            print(f"   ✗ Server startup issue")
            print(f"     stderr: {stderr}")
            all_good = False
    except subprocess.TimeoutExpired:
        # This is actually good - server is running
        print(f"   ✓ Server starts and runs continuously")
    except Exception as e:
        print(f"   ✗ Error testing server: {e}")
        all_good = False

    # Summary
    print()
    print("=" * 70)
    if all_good:
        print("✓ ALL CHECKS PASSED")
        print()
        print("Next steps:")
        print("1. Restart Claude Code (if it's currently running)")
        print("2. In Claude Code, type: /mcp list")
        print("3. You should see 'sovr-learning' in the list")
        print()
        print("Usage:")
        print("- Ask Claude: 'What patterns has SOVR learned?'")
        print("- Use tools: query_learned_patterns, log_observation, get_similar_past_fixes")
        print()
    else:
        print("✗ SOME CHECKS FAILED")
        print()
        print("To fix issues:")
        print("1. Install dependencies: pip install mcp")
        print("2. Run installer: python install_claude_code_extension.py")
        print("3. Run this verification again")
        print()

    print("=" * 70)
    return all_good


if __name__ == "__main__":
    success = verify_installation()
    sys.exit(0 if success else 1)
