"""
SOVR – Main entrypoint
"""

import sys
from pathlib import Path

# Ensure project root is in path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dev_agent_coordinator import DevAgentCoordinator
from app.startup_themes import show_startup


def main():
    """Interactive CLI mode for SOVR."""
    import argparse
    import json

    parser = argparse.ArgumentParser(description="SOVR Dev Agent - Interactive Mode")
    parser.add_argument(
        "task",
        nargs="*",
        help="Natural language description of the change to make.",
    )
    parser.add_argument(
        "--root",
        type=str,
        default=".",
        help="Project root directory (default: current directory).",
    )
    parser.add_argument(
        "--cluster",
        action="store_true",
        help="Attempt to run in cluster mode (A/B/C). Falls back to single-node on failure.",
    )
    parser.add_argument(
        "--theme",
        type=str,
        choices=["cyber", "minimal", "retro", "hacker", "neon", "random"],
        default="hacker",
        help="Startup theme (default: hacker)",
    )
    parser.add_argument(
        "--no-banner",
        action="store_true",
        help="Skip the startup banner",
    )
    args = parser.parse_args()

    task_text = " ".join(args.task).strip()

    if not task_text:
        # Interactive mode - show awesome startup!
        if not args.no_banner:
            show_startup(
                theme=args.theme,
                project_root=Path(args.root).resolve(),
                show_tips=True
            )

        coord = DevAgentCoordinator(project_root=args.root, quiet=False)

        while True:
            try:
                task_text = input("Describe change> ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting...")
                break

            if task_text.lower() in ("exit", "quit"):
                break

            if not task_text:
                continue

            result = coord.run_task(task_text, cluster=args.cluster)
            print(json.dumps({
                "mode": result.mode,
                "success": result.success,
                "strategy": result.strategy,
            }, indent=2))
    else:
        # Single task mode
        coord = DevAgentCoordinator(project_root=args.root, quiet=False)
        result = coord.run_task(task_text, cluster=args.cluster)
        print(json.dumps({
            "mode": result.mode,
            "success": result.success,
            "strategy": result.strategy,
            "final_patches": result.final_patches,
            "metadata": result.metadata,
        }, indent=2, default=str))


if __name__ == "__main__":
    main()
