#!/usr/bin/env python3
"""
Test all startup themes.

Usage: python test_themes.py [theme_name]
"""

import sys
import time
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from app.startup_themes import show_startup, THEMES


def test_theme(theme_name: str):
    """Test a specific theme."""
    print(f"\n{'='*70}")
    print(f"Testing theme: {theme_name.upper()}")
    print(f"{'='*70}\n")

    show_startup(
        theme=theme_name,
        project_root=Path.cwd(),
        show_tips=True
    )

    print("\n" + "="*70 + "\n")
    time.sleep(2)


def test_all_themes():
    """Test all available themes."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   SOVR Startup Themes Test Suite                            ║
║   Testing all available themes...                           ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")

    time.sleep(1)

    for theme_name in THEMES.keys():
        test_theme(theme_name)

    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   All themes tested!                                         ║
║                                                              ║
║   To use a theme:                                            ║
║   python -m app --theme <theme_name>                         ║
║                                                              ║
║   Available themes:                                          ║
║   cyber, minimal, retro, hacker, neon, random                ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")


def main():
    if len(sys.argv) > 1:
        theme = sys.argv[1].lower()
        if theme not in THEMES:
            print(f"Unknown theme: {theme}")
            print(f"Available themes: {', '.join(THEMES.keys())}")
            sys.exit(1)
        test_theme(theme)
    else:
        test_all_themes()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted.")
