#!/usr/bin/env python3
"""Test if the SOVR adapter can be loaded."""

import sys
from pathlib import Path

def test_adapter():
    """Test adapter loading."""
    project_root = Path(__file__).parent.resolve()

    print(f"Testing SOVR adapter...")
    print(f"Project root: {project_root}\n")

    # Add to path
    sys.path.insert(0, str(project_root))

    try:
        print("1. Importing LightweightSOVR...")
        from app.claude_code_adapter import LightweightSOVR
        print("   ✓ Import successful\n")

        print("2. Initializing adapter...")
        adapter = LightweightSOVR(project_root=project_root, quiet=False)
        print("   ✓ Initialization successful\n")

        print("3. Testing methods...")

        # Test get_learned_patterns
        print("   - get_learned_patterns()...")
        patterns = adapter.get_learned_patterns(limit=5)
        print(f"     ✓ Found {len(patterns)} patterns")

        # Test get_architectural_decisions
        print("   - get_architectural_decisions()...")
        decisions = adapter.get_architectural_decisions(limit=5)
        print(f"     ✓ Found {len(decisions)} decisions")

        # Test get_project_summary
        print("   - get_project_summary()...")
        summary = adapter.get_project_summary()
        print(f"     ✓ Summary generated ({len(summary)} chars)")

        print("\n✓ All adapter tests passed!")
        return True

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_adapter()
    sys.exit(0 if success else 1)
