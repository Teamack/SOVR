import json
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
report_path = ROOT / "reorganize_report.json"

print("🔍 Loading reorganization report...")

if not report_path.exists():
    raise FileNotFoundError("reorganize_report.json not found. Cannot undo moves.")

with open(report_path, "r", encoding="utf-8") as f:
    report = json.load(f)

operations = report.get("operations", [])

if not operations:
    print("No operations found. Nothing to undo.")
    exit(0)

print(f"🔄 Reversing {len(operations)} operations...")

# Reverse order (undo in reverse)
for op in reversed(operations):
    src = ROOT / op["source"]      # original source path
    dst = ROOT / op["target"]      # where the file was moved

    # The move we need to apply is: dst → src
    if dst.exists():
        src.parent.mkdir(parents=True, exist_ok=True)
        print(f"  ↩ Undo: {dst} → {src}")
        shutil.move(str(dst), str(src))
    else:
        print(f"  ⚠ Skipped (missing): {dst}")

print("\n🎉 Undo complete!")
