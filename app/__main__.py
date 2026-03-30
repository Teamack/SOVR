"""
SOVR – Main entrypoint
"""

import sys
import pathlib

# dev_agent_coordinator.py lives at the project root, not inside app/
_root = pathlib.Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from dev_agent_coordinator import main as agent_main  # noqa: E402


def main():
    agent_main()


if __name__ == "__main__":
    main()
