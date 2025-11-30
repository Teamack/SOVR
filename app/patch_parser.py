#!/usr/bin/env python3
"""
patch_parser.py v6.0 — Ultra-Hardened Patch Block Extractor for SOVR Model-3

This parser is the FIRST LINE OF DEFENSE for safe patch handling.

Mission-critical guarantees:
    ✓ Extract well-formed patch blocks with no corruption
    ✓ NEVER guess semantics — ONLY isolate blocks
    ✓ Auto-recover from malformed or partially-open LLM output
    ✓ Support #PATCH / #ENDPATCH pairs (canonical format)
    ✓ Support fenced ```patch and ```diff blocks
    ✓ Never merge two blocks incorrectly
    ✓ Never lose a block because of indentation or formatting noise
    ✓ Never throw — always return a safe list

This module must remain PURE:
    • No filesystem writes
    • No eval
    • No AST analysis
    • No business logic
"""

from __future__ import annotations
import re
from typing import List


class PatchParser:
    """Extracts clean, normalized patch blocks from arbitrary LLM output."""

    # Recognize "#PATCH" or "# PATCH" etc.
    PATCH_START = re.compile(r"^\s*#\s*PATCH\b", re.IGNORECASE)
    PATCH_END   = re.compile(r"^\s*#\s*ENDPATCH\b", re.IGNORECASE)

    # Recognize fenced code blocks ```patch or ```diff
    FENCE_START = re.compile(r"^\s*```(patch|diff)\s*$", re.IGNORECASE)
    FENCE_END   = re.compile(r"^\s*```\s*$")

    def parse_llm_response(self, text: str) -> List[str]:
        """
        Extract ALL patch blocks from raw LLM output.

        Returns:
            List[str] — each element is a complete #PATCH...#ENDPATCH block.
        """

        # -------------------------------------------------------------
        # BASIC SANITY CHECK
        # -------------------------------------------------------------
        if not text or not text.strip():
            return []

        # Normalize line endings
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = text.split("\n")

        patches: List[str] = []
        current: List[str] = []

        in_patch = False
        in_fence = False
        fence_type = None

        # -------------------------------------------------------------
        # LINE SCAN
        # -------------------------------------------------------------
        for raw_line in lines:
            line = raw_line.rstrip("\n")

            # ---------------------------------------------------------
            # CASE A — Explicit #PATCH
            # ---------------------------------------------------------
            if self.PATCH_START.search(line):
                # If a previous patch was left open → auto-close it
                if in_patch and current:
                    if not any(self.PATCH_END.search(l) for l in current):
                        current.append("#ENDPATCH")
                    patches.append("\n".join(current))
                    current = []

                in_patch = True
                in_fence = False
                fence_type = None
                current.append("#PATCH")
                continue

            # ---------------------------------------------------------
            # CASE B — Explicit #ENDPATCH
            # ---------------------------------------------------------
            if self.PATCH_END.search(line):
                if in_patch:
                    current.append("#ENDPATCH")
                    patches.append("\n".join(current))
                    current = []
                in_patch = False
                in_fence = False
                fence_type = None
                continue

            # ---------------------------------------------------------
            # CASE C — Fenced block start: ```patch or ```diff
            # ---------------------------------------------------------
            fence_match = self.FENCE_START.match(line.strip())
            if fence_match:
                t = fence_match.group(1).lower()

                # Start a new patch if not inside one
                if not in_patch:
                    in_patch = True
                    in_fence = True
                    fence_type = t
                    current.append("#PATCH")
                else:
                    # Inside an existing patch, just switch to fenced parsing
                    in_fence = True
                    fence_type = t
                continue

            # ---------------------------------------------------------
            # CASE D — Fenced block end: ```
            # ---------------------------------------------------------
            if self.FENCE_END.match(line.strip()):
                if in_patch and in_fence and fence_type in ("patch", "diff"):
                    # Complete block
                    current.append("#ENDPATCH")
                    patches.append("\n".join(current))
                    current = []
                    in_patch = False
                # Reset fence context even if malformed
                in_fence = False
                fence_type = None
                continue

            # ---------------------------------------------------------
            # CASE E — Inside a patch
            # ---------------------------------------------------------
            if in_patch:
                current.append(line)
                continue

            # ---------------------------------------------------------
            # CASE F — Ignore all noise when not in patch
            # ---------------------------------------------------------
            continue

        # -------------------------------------------------------------
        # EOF CLEANUP — auto-complete a trailing open patch
        # -------------------------------------------------------------
        if in_patch and current:
            if not any(self.PATCH_END.search(l) for l in current):
                current.append("#ENDPATCH")
            patches.append("\n".join(current))

        return patches
