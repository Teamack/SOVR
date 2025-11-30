#!/usr/bin/env python3
"""
debug_paths.py - Quick diagnostic tool
"""

from pathlib import Path
import os

print("Current working directory:", os.getcwd())
print("Project root (from Path.cwd()):", Path.cwd())
print("\nLooking for patcher.py...")

root = Path.cwd()

# Check root
patcher_root = root / "patcher.py"
print(f"\n1. Checking {patcher_root}")
print(f"   Exists: {patcher_root.exists()}")

# Check scripts/
patcher_scripts = root / "scripts" / "patcher.py"
print(f"\n2. Checking {patcher_scripts}")
print(f"   Exists: {patcher_scripts.exists()}")

# Find ALL patcher.py files
print("\n3. Searching entire tree for patcher.py...")
for f in root.rglob("patcher.py"):
    print(f"   Found: {f}")

print("\nDirectory structure:")
for item in root.iterdir():
    if item.is_dir():
        print(f"  [DIR]  {item.name}/")
    else:
        print(f"  [FILE] {item.name}")