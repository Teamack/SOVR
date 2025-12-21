#!/usr/bin/env python3
"""
SOVR Claude Code Extension Installer

Quick setup script to configure SOVR as a learning extension for Claude Code.
"""

import json
import os
import sys
from pathlib import Path
import shutil


def main():
    print("=" * 70)
    print("SOVR Learning Extension for Claude Code - Installation")
    print("=" * 70)
    print()

    # Determine project root
    project_root = Path(__file__).parent.resolve()
    print(f"Project root: {project_root}")
    print()

    # Check if required files exist
    required_files = [
        "sovr_mcp_server.py",
        "app/claude_code_adapter.py",
        "app/claude_code_observer.py",
        ".claude/sovr-settings.json",
        ".claude/hooks/post-tool.sh",
        ".claude/skills/sovr.sh"
    ]

    print("Checking required files...")
    missing_files = []
    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            print(f"  ✓ {file_path}")
        else:
            print(f"  ✗ {file_path} (MISSING)")
            missing_files.append(file_path)

    if missing_files:
        print()
        print("ERROR: Missing required files. Please ensure all files are present.")
        sys.exit(1)

    print()
    print("All required files found!")
    print()

    # Step 1: Update .claude/settings.local.json
    print("Step 1: Configuring MCP server...")
    settings_file = project_root / ".claude" / "settings.local.json"

    # Load or create settings
    if settings_file.exists():
        with open(settings_file, 'r', encoding='utf-8') as f:
            settings = json.load(f)
        print(f"  Loaded existing settings from {settings_file}")
    else:
        settings = {}
        print(f"  Creating new settings file")

    # Add MCP server configuration
    if "mcpServers" not in settings:
        settings["mcpServers"] = {}

    # Convert paths to forward slashes for cross-platform compatibility
    server_path = str(project_root / "sovr_mcp_server.py").replace("\\", "/")
    project_path = str(project_root).replace("\\", "/")

    settings["mcpServers"]["sovr-learning"] = {
        "command": "python",
        "args": [server_path, project_path],
        "env": {}
    }

    # Write settings
    settings_file.parent.mkdir(parents=True, exist_ok=True)
    with open(settings_file, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2)

    print(f"  ✓ MCP server configured in {settings_file}")
    print()

    # Step 2: Make scripts executable (Unix only)
    if os.name != 'nt':  # Not Windows
        print("Step 2: Making scripts executable...")
        scripts = [
            ".claude/hooks/post-tool.sh",
            ".claude/skills/sovr.sh"
        ]

        for script_path in scripts:
            full_path = project_root / script_path
            os.chmod(full_path, 0o755)
            print(f"  ✓ Made {script_path} executable")
        print()
    else:
        print("Step 2: Skipping (Windows detected - using .bat files)")
        print()

    # Step 3: Create .devforge directory
    print("Step 3: Initializing memory storage...")
    devforge_dir = project_root / ".devforge"
    devforge_dir.mkdir(exist_ok=True)
    (devforge_dir / "events").mkdir(exist_ok=True)
    (devforge_dir / "claude_code_observations").mkdir(exist_ok=True)
    (devforge_dir / "semantic_cache").mkdir(exist_ok=True)
    print(f"  ✓ Created memory directories in {devforge_dir}")
    print()

    # Step 4: Test MCP server
    print("Step 4: Testing MCP server...")
    test_cmd = f'python "{server_path}"'
    print(f"  You can test the server manually with: {test_cmd}")
    print(f"  (Press Ctrl+C to stop after seeing 'SOVR MCP Server started')")
    print()

    # Installation complete
    print("=" * 70)
    print("Installation Complete!")
    print("=" * 70)
    print()
    print("Next steps:")
    print()
    print("1. Start Claude Code:")
    print("   claude-code")
    print()
    print("2. Verify MCP server is connected:")
    print("   Type: /mcp list")
    print("   You should see 'sovr-learning' in the list")
    print()
    print("3. Try the /sovr skill:")
    print("   Type: /sovr summary")
    print()
    print("4. Start coding! SOVR will learn from your patterns automatically.")
    print()
    print("Documentation:")
    print(f"  - Integration Guide: {project_root / '.claude' / 'CLAUDE_CODE_INTEGRATION.md'}")
    print(f"  - Settings: {project_root / '.claude' / 'sovr-settings.json'}")
    print()
    print("Troubleshooting:")
    print(f"  - MCP Server: python {server_path}")
    print(f"  - Logs: {devforge_dir / 'claude_code_observations'}")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
