#!/usr/bin/env python3
"""
patcher.py v6.0 – Hardened Patch Engine for SOVR Model-3
--------------------------------------------------------

Role in the system
------------------
This module is the **filesystem patch applier** for SOVR.

- It is invoked as a standalone CLI process by:
    • dev_agent_coordinator.py  (Node A – primary)
    • dev_nuclear.py            (Node B – mirror)

- It receives one or more patch blocks on STDIN and:
    • Parses them using PatchParser
    • Applies them to the target files in the working tree
    • Performs syntax checks for Python files
    • Uses atomic writes where appropriate
    • Restores originals on failure

- It does **NOT**:
    • Call any LLMs
    • Perform simulations
    • Touch cluster_state.json
    • Emit JSON for RPC (only human-readable logs)

Supported patch operations
--------------------------
Each patch is a dict shaped like:

    {
        "file": "relative/path/to/file.py",
        "type": "append" | "insert_at_top" | "replace"
                 "insert_before" | "insert_after" | "delete_block",
        "match": "<text to locate>",
        "start": "<start sentinel for delete_block>",
        "end":   "<end sentinel for delete_block>",
        "content": "<replacement or insertion text>",
    }

All operations remain:
    append
    insert_at_top
    replace
    insert_before
    insert_after
    delete_block
"""

from __future__ import annotations

import ast
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.patch_parser import PatchParser  # Fixed: was missing 'app.' prefix


# ============================================================================
# NORMALIZATION / FUZZY MATCH
# ============================================================================


def normalize_text(text: str) -> str:
    """Normalize text for fuzzy matching."""
    if not text:
        return ""
    text = text.replace(r"\'", "'").replace(r"\"", '"')
    text = text.replace("\r", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def find_fuzzy_match(
    haystack: str,
    needle: str,
    threshold: float = 0.70,
) -> Optional[Tuple[int, int, float]]:
    """
    Find an approximate match for `needle` inside `haystack`.

    Returns (start_line_idx, end_line_idx, similarity) or None.
    """
    if not needle.strip():
        return None

    lines = haystack.split("\n")
    needle_lines = needle.split("\n")

    norm = normalize_text(needle)
    best: Optional[Tuple[int, int, float]] = None
    best_sim = 0.0

    window_len = max(1, len(needle_lines) + 2)

    for i in range(len(lines)):
        window = "\n".join(lines[i : i + window_len])
        sim = difflib.SequenceMatcher(None, normalize_text(window), norm).ratio()
        if sim > best_sim:
            best_sim = sim
            best = (i, i + window_len, sim)

    if best and best[2] >= threshold:
        return best

    return None


# ============================================================================
# SYNTAX VALIDATION
# ============================================================================


def _validate_python_syntax(path: Path, text: str) -> None:
    """
    Validate Python syntax using ast.parse.

    Raises SyntaxError if the new text is invalid.
    """
    try:
        ast.parse(text, filename=str(path))
    except Exception as e:
        raise SyntaxError(f"Invalid Python syntax after patch in {path}: {e}") from e


# ============================================================================
# ATOMIC WRITE
# ============================================================================


def _atomic_write(path: Path, new_text: str, is_python: bool, original: str) -> Tuple[bool, str]:
    """
    Atomically write new_text to path.

    - For .py files, perform syntax validation before replacing.
    - Uses a temp file and replace() to avoid torn writes.
    - On failure, restores original content.

    Returns (success, error_message_or_empty).
    """
    tmp_path = path.with_suffix(path.suffix + ".tmp")

    try:
        # Validate syntax for Python text *before* touching disk
        if is_python:
            _validate_python_syntax(path, new_text)

        # Write to temp file first
        tmp_path.write_text(new_text, encoding="utf-8")

        # Replace original with temp atomically
        tmp_path.replace(path)
        return True, ""

    except Exception as e:
        # Attempt to restore original file content if it existed
        try:
            path.write_text(original, encoding="utf-8")
        except Exception:
            # Best-effort; failure here is logged but not re-raised
            pass

        return False, str(e)

    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                # Non-fatal cleanup failure
                pass


# ============================================================================
# CORE PATCH APPLICATION
# ============================================================================


def _apply_single_patch(path: Path, patch: Dict[str, Any]) -> Tuple[bool, str]:
    """
    Applies a SINGLE patch safely.

    Returns (success, error_message_or_empty).

    Patch keys:
        file, type, content, match, start, end
    """
    if not path.exists():
        return False, f"[ERROR] File not found: {path}"

    try:
        original = path.read_text(encoding="utf-8")
    except Exception as e:
        return False, f"[ERROR] Could not read file {path}: {e}"

    lines = original.split("\n")
    ptype = (patch.get("type") or "").strip()
    content = patch.get("content") or ""
    match_text = patch.get("match") or ""
    start = patch.get("start")
    end = patch.get("end")
    is_python = path.suffix == ".py"

    # -----------------------------------------------------------------------
    # APPEND
    # -----------------------------------------------------------------------
    if ptype == "append":
        new_text = original.rstrip() + ("\n\n" if original.strip() else "") + content + "\n"
        return _atomic_write(path, new_text, is_python, original)

    # -----------------------------------------------------------------------
    # INSERT AT TOP
    # -----------------------------------------------------------------------
    if ptype == "insert_at_top":
        new_text = content + "\n\n" + original
        return _atomic_write(path, new_text, is_python, original)

    # -----------------------------------------------------------------------
    # REPLACE
    # -----------------------------------------------------------------------
    if ptype == "replace":
        if match_text:
            # First try simple substring replacement once
            if match_text in original:
                new_text = original.replace(match_text, content, 1)
                return _atomic_write(path, new_text, is_python, original)

            # Fuzzy replacement if exact match fails
            fuzz = find_fuzzy_match(original, match_text)
            if fuzz:
                s, e, _ = fuzz
                new_lines = lines[:s] + content.split("\n") + lines[e:]
                return _atomic_write(path, "\n".join(new_lines), is_python, original)

            return False, f"[ERROR] No match found for replace in {path}"

        # No 'match' specified → try intelligent import-block replacement
        import_start = None
        import_end = None
        for i, ln in enumerate(lines):
            if ln.strip().startswith(("import ", "from ")):
                if import_start is None:
                    import_start = i
                import_end = i

        if import_start is not None and import_end is not None:
            new_lines = (
                lines[:import_start]
                + content.split("\n")
                + lines[import_end + 1 :]
            )
            return _atomic_write(path, "\n".join(new_lines), is_python, original)

        return False, "[ERROR] replace with empty match but no import block found."

    # -----------------------------------------------------------------------
    # INSERT BEFORE / AFTER
    # -----------------------------------------------------------------------
    if ptype in ("insert_before", "insert_after"):
        if not match_text:
            return False, f"[ERROR] {ptype} missing match text."

        idx: Optional[int] = None

        # Exact search first
        for i, ln in enumerate(lines):
            if match_text in ln:
                idx = i
                break

        # Fuzzy fallback if exact fails
        if idx is None:
            best_idx = None
            best_sim = 0.0
            norm = normalize_text(match_text)
            for i, ln in enumerate(lines):
                sim = difflib.SequenceMatcher(None, normalize_text(ln), norm).ratio()
                if sim > best_sim:
                    best_sim = sim
                    best_idx = i
            if best_idx is not None and best_sim >= 0.7:
                idx = best_idx

        if idx is None:
            return False, f"[ERROR] No insertion target found in {path}"

        insertion_lines = content.split("\n")

        if ptype == "insert_before":
            new = lines[:idx] + insertion_lines + lines[idx:]
        else:  # insert_after
            new = lines[: idx + 1] + insertion_lines + lines[idx + 1 :]

        return _atomic_write(path, "\n".join(new), is_python, original)

    # -----------------------------------------------------------------------
    # DELETE BLOCK
    # -----------------------------------------------------------------------
    if ptype == "delete_block":
        if not start or not end:
            return False, "[ERROR] delete_block requires start and end patterns"

        try:
            pattern = re.compile(
                re.escape(start) + r".*?" + re.escape(end),
                re.DOTALL,
            )
            new_text = re.sub(pattern, "", original)
            return _atomic_write(path, new_text, is_python, original)
        except Exception as e:
            return False, f"[ERROR] delete_block failed for {path}: {e}"

    return False, f"[ERROR] Unknown patch type: {ptype!r} in {path}"


# ============================================================================
# PATCH ENGINE
# ============================================================================


class PatchEngine:
    """
    Stateless patch-applier for SOVR.

    - Consumes a list of patch blocks (raw text or parsed dicts).
    - Applies them one-by-one.
    - Aggregates errors and success status.

    This engine deliberately does **not**:
    - Perform simulations
    - Talk to LLMs
    - Touch cluster_state.json

    The agents (A/B) handle:
    - Context building
    - LLM orchestration
    - Simulation + impact analysis
    - Quorum for cluster core files
    """

    def __init__(self, project_root: str = ".") -> None:
        self.root = Path(project_root).resolve()
        self.parser = PatchParser()

    def _parse_block_to_dict(self, text: str) -> Dict[str, Any]:
        """
        Convert a single patch block (text) into a patch dict.

        We piggyback on the same semantics as PatchParser, but maintain
        a local mapping for file/type/match/start/end/content.
        """
        block = text.strip().split("\n")
        headers: Dict[str, Any] = {}
        content_lines: List[str] = []
        inside_content = False

        for ln in block:
            stripped = ln.strip()
            if stripped.startswith("file:"):
                headers["file"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("type:"):
                headers["type"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("match:"):
                headers["match"] = stripped.split(":", 1)[1]
            elif stripped.startswith("start:"):
                headers["start"] = stripped.split(":", 1)[1]
            elif stripped.startswith("end:"):
                headers["end"] = stripped.split(":", 1)[1]
            elif stripped == "---":
                # Toggle content region between the first and second '---'
                inside_content = not inside_content
            else:
                if inside_content:
                    content_lines.append(ln)

        headers["content"] = "\n".join(content_lines)
        return headers

    def apply_patches(self, raw_text: str) -> Dict[str, Any]:
        """
        Apply all patches contained in raw_text.

        raw_text:
            string from STDIN, containing one or more #PATCH blocks.

        Returns:
            {
              "success": bool,
              "applied": int,
              "failed": int,
              "errors": [str, ...]
            }
        """
        # Let PatchParser split into logical blocks first
        blocks = self.parser.parse_llm_response(raw_text)
        if not blocks:
            return {
                "success": False,
                "applied": 0,
                "failed": 0,
                "errors": ["No patch blocks (#PATCH ... #ENDPATCH) found."],
            }

        applied = 0
        failed = 0
        errors: List[str] = []

        for idx, blk in enumerate(blocks, start=1):
            patch_dict = self._parse_block_to_dict(blk)

            file_rel = patch_dict.get("file") or ""
            if not file_rel:
                failed += 1
                errors.append(f"[PATCH {idx}] Missing 'file' field.")
                continue

            path = self.root / file_rel

            ok, err = _apply_single_patch(path, patch_dict)
            if ok:
                applied += 1
            else:
                failed += 1
                errors.append(f"[PATCH {idx}] {err}")

        return {
            "success": failed == 0,
            "applied": applied,
            "failed": failed,
            "errors": errors,
        }


# ============================================================================
# CLI ENTRYPOINT
# ============================================================================


def main() -> None:
    """
    CLI entrypoint.

    Usage:
        ... | python patcher.py
    or:
        python patcher.py < patches.txt

    Behavior:
    - Reads ALL stdin as a single string.
    - Applies all patch blocks in order.
    - Prints human-readable summary to stdout.
    - Exits with code 0 on full success, 1 on failure.
    """
    project_root = Path(".").resolve()
    engine = PatchEngine(str(project_root))

    if sys.stdin.isatty():
        print(
            "[patcher] No stdin detected. "
            "Pipe in #PATCH blocks from Dev-Nuclear or provide a file via redirection."
        )
        sys.exit(1)

    raw = sys.stdin.read()
    if not raw.strip():
        print("[patcher] Empty input; nothing to do.")
        sys.exit(1)

    result = engine.apply_patches(raw)

    # Human-readable log; this is NOT used in any JSON RPC path
    print("\n[patcher] Patch results")
    print("----------------------")
    print(f"  Applied: {result['applied']}")
    print(f"  Failed:  {result['failed']}")

    if result["errors"]:
        print("\n[patcher] Errors:")
        for err in result["errors"]:
            print("  -", err)

    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
