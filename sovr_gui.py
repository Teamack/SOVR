#!/usr/bin/env python3
"""
SOVR GUI Launcher
=================

Launch the SOVR graphical user interface.

Usage:
    python sovr_gui.py [--project PATH]

The GUI provides:
- Project selection and management
- Real-time health monitoring with self-audit
- Agent control (Forge, Oracle, Temporal, Impact, etc.)
- Task execution interface
- Multi-agent debate orchestration
- Memory and context viewer
- Self-healing recommendations
- Real-time logging
"""

import sys
import os
from pathlib import Path

# Ensure we're running from the right directory
PROJECT_ROOT = Path(__file__).parent.resolve()
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))


def check_dependencies():
    """Check and report missing dependencies."""
    missing = []

    try:
        import tkinter
    except ImportError:
        missing.append("tkinter (usually included with Python)")

    # These are optional but recommended
    optional_missing = []
    try:
        import anthropic
    except ImportError:
        optional_missing.append("anthropic")

    try:
        import openai
    except ImportError:
        optional_missing.append("openai")

    if missing:
        print("ERROR: Missing required dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nPlease install them and try again.")
        sys.exit(1)

    if optional_missing:
        print("NOTE: Some optional dependencies are missing:")
        for dep in optional_missing:
            print(f"  - {dep}")
        print("Some features may be limited.\n")


def main():
    """Main entry point for SOVR GUI."""
    import argparse

    parser = argparse.ArgumentParser(
        description="SOVR - Self-Optimizing Versioning Repository GUI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python sovr_gui.py                    # Launch GUI, select project later
  python sovr_gui.py --project .        # Launch with current directory
  python sovr_gui.py --project /path    # Launch with specific project
        """,
    )
    parser.add_argument(
        "--project", "-p",
        type=str,
        default=None,
        help="Project root directory to open on startup",
    )
    parser.add_argument(
        "--theme",
        type=str,
        choices=["dark", "light"],
        default="dark",
        help="UI theme (default: dark)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug output",
    )

    args = parser.parse_args()

    # Check dependencies
    check_dependencies()

    # Print startup banner
    print("""
    ███████╗ ██████╗ ██╗   ██╗██████╗
    ██╔════╝██╔═══██╗██║   ██║██╔══██╗
    ███████╗██║   ██║██║   ██║██████╔╝
    ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗
    ███████║╚██████╔╝ ╚████╔╝ ██║  ██║
    ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝

    Self-Optimizing Versioning Repository
    AI Development Agent v0.1.0
    """)

    print("Starting GUI...")

    # Import and launch GUI
    try:
        from gui.main_window import SOVRApplication

        app = SOVRApplication()

        # Set project if specified
        if args.project:
            project_path = Path(args.project).resolve()
            if project_path.exists():
                app._set_project(project_path)
            else:
                print(f"Warning: Project path not found: {args.project}")

        # Run the application
        app.run()

    except Exception as e:
        print(f"\nError launching GUI: {e}")
        if args.debug:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
