#!/usr/bin/env python3
"""
patch_parser.py – SOVR Model-3 Patch Parser v4.0
------------------------------------------------

Responsibilities:
    • Extract STRICT multi-file patch blocks from LLM output
    • Reject malformed patches with clear reasons
    • Normalize file paths
    • Output a PatchSet used by ForgeAgent → Simulator → Memory

Supported Formats:
    #PATCH file=path/to/file.py
    ```patch
    #PATCH file=...
    ```
    <PATCH file="..."> ... </PATCH>

Never executes code. Strictly parses text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional


# ======================================================================
# Dataclass to hold the final patch set
# ======================================================================

@dataclass
class PatchSet:
    files: Dict[str, str]
    errors: List[str]

    def is_valid(self) -> bool:
        return len(self.errors) == 0 and len(self.files) > 0

    def as_dict(self) -> Dict[str, str]:
        """Dict[path: str → new_content: str]"""
        return self.files

    def summary(self) -> str:
        return f"{len(self.files)} file(s) patched."


# ======================================================================
# Patch Parser v4.0
# ======================================================================

class PatchParser:
    """
    Hardened parsing of patch blocks.

    What counts as a valid patch block:
        #PATCH file=path/to/file.py
        <content until next PATCH block or EOF>

    Invalid blocks (missing file=..., empty content, duplicate keys)
    are rejected safely.

    No nested structures. No execution. No path traversal allowed.
    """

    # Regex for patch block header:
    PATCH_HEADER = re.compile(
        r"^\s*#PATCH\s+file=(?P<file>[^\s]+)\s*$",
        re.IGNORECASE | re.MULTILINE
    )

    # Optional alt block format:
    ALT_HEADER = re.compile(
        r"<PATCH\s+file=\"(?P<file>[^\"]+)\">",
        re.IGNORECASE
    )

    ALT_FOOTER = re.compile(
        r"</PATCH>",
        re.IGNORECASE
    )

    # Disallowed file paths (security)
    FORBIDDEN = ("..", "~", "//", "\\\\", "\x00")

    # Simple path sanitizer
    @staticmethod
    def _sanitize_path(path: str) -> Optional[str]:
        for bad in PatchParser.FORBIDDEN:
            if bad in path:
                return None
        return path.strip().replace("\\", "/")

    # --------------------------------------------------------------
    # LEGACY PARSER (for patcher.py CLI compatibility)
    # --------------------------------------------------------------

    def parse_llm_response(self, text: str) -> List[str]:
        """
        Extract raw patch block texts from LLM response.

        Returns list of raw block strings (for patcher.py compatibility).
        Supports formats:
            - #PATCH ... #ENDPATCH blocks
            - #PATCH file=... (consecutive blocks)
        """
        blocks = []

        # Try #PATCH ... #ENDPATCH format first
        endpatch_pattern = re.compile(
            r"#PATCH\s+(.*?)#ENDPATCH",
            re.DOTALL | re.IGNORECASE
        )
        matches = endpatch_pattern.findall(text)
        if matches:
            return [m.strip() for m in matches if m.strip()]

        # Fall back to #PATCH file=... format (blocks separated by next #PATCH)
        header_matches = list(self.PATCH_HEADER.finditer(text))
        if header_matches:
            for idx, match in enumerate(header_matches):
                start = match.start()
                if idx + 1 < len(header_matches):
                    end = header_matches[idx + 1].start()
                else:
                    end = len(text)
                block = text[start:end].strip()
                if block:
                    blocks.append(block)

        return blocks

    # --------------------------------------------------------------
    # MAIN PARSER
    # --------------------------------------------------------------

    def parse_patch_text(self, text: str) -> PatchSet:
        """
        Extract all #PATCH blocks from LLM text.
        Returns PatchSet(files, errors).
        """

        files: Dict[str, str] = {}
        errors: List[str] = []

        # Try parsing #PATCH format first
        blocks = self._extract_patch_blocks(text)

        # If none found → try XML-style <PATCH>...</PATCH>
        if not blocks:
            blocks = self._extract_alt_blocks(text)

        if not blocks:
            return PatchSet(files, ["No valid patch blocks found"])

        # Convert raw blocks → dictionary
        for file_path, content in blocks:
            clean = self._sanitize_path(file_path)
            if not clean:
                errors.append(f"Rejected forbidden path: {file_path}")
                continue

            if clean in files:
                errors.append(f"Duplicate patch for file: {clean}")
                continue

            if not content.strip():
                errors.append(f"Empty patch content for: {clean}")
                continue

            files[clean] = content.rstrip() + "\n"

        return PatchSet(files, errors)

    # --------------------------------------------------------------
    # Standard #PATCH parser
    # --------------------------------------------------------------

    def _extract_patch_blocks(self, text: str) -> List[tuple]:
        """
        Return list of (file_path, content) for #PATCH blocks.
        """
        blocks = []
        matches = list(self.PATCH_HEADER.finditer(text))
        if not matches:
            return []

        for idx, match in enumerate(matches):
            file_path = match.group("file")
            start = match.end()

            # Determine block end
            if idx + 1 < len(matches):
                end = matches[idx + 1].start()
            else:
                end = len(text)

            content = text[start:end].strip("\n ")
            blocks.append((file_path, content))

        return blocks

    # --------------------------------------------------------------
    # ALT format <PATCH file="..."> ... </PATCH>
    # --------------------------------------------------------------

    def _extract_alt_blocks(self, text: str) -> List[tuple]:
        blocks = []
        opens = list(self.ALT_HEADER.finditer(text))
        closes = list(self.ALT_FOOTER.finditer(text))

        if not opens or not closes:
            return []

        ci = 0
        for op in opens:
            file_path = op.group("file")
            start = op.end()

            # Find matching close
            while ci < len(closes) and closes[ci].start() < start:
                ci += 1
            if ci >= len(closes):
                break

            end = closes[ci].start()
            ci += 1

            content = text[start:end].strip("\n ")
            blocks.append((file_path, content))

        return blocks
