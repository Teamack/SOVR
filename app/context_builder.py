#!/usr/bin/env python3
"""
context_builder.py

Context Builder – Produces structured, safe, tightly controlled
prompt context for DevAgentNuclear and related modules.

Inputs:
    • CodebaseIndexer (already indexed)
    • task string
    • list of relevant files

Outputs:
    • a single structured text block with:
        - system header
        - task description
        - project summary
        - file summaries
        - optionally, small code snippets
        - import graph
        - domain overview
        - token estimate (optional)

Security / Hardening:
    • No execution of user code
    • No dynamic imports
    • No remote calls
    • No eval/exec
    • Multiple guards against runaway context
"""

from __future__ import annotations

import math
import textwrap
from pathlib import Path
from typing import Dict, List, Optional, Any

from app.codebase_indexer import CodebaseIndexer


class ContextBuilder:
    """
    Builds full structured context for patch generation and analysis.
    Compatible with both:
        - flat legacy architectures (v0.1.0)
        - multi-domain modular architectures (v1.0)
    """

    def __init__(self, indexer: CodebaseIndexer) -> None:
        self.indexer = indexer
        # Soft safety limits — not hard caps but guide truncation behavior
        self.max_files = 12
        self.max_snippet_lines = 200
        self.max_total_tokens = 15000

    # ============================================================
    # PUBLIC API
    # ============================================================

    def build_from_task(self, task: str) -> str:
        """
        Build context automatically by finding relevant files for a task.

        This is a convenience method that:
        1. Uses the indexer to find files relevant to the task
        2. Builds the full context from those files

        Args:
            task: Natural language task description

        Returns:
            Structured context string for LLM consumption
        """
        # Find relevant files using the indexer
        relevant_files = self.indexer.find_relevant_files(task, max_files=self.max_files)
        return self.build_context(task, relevant_files)

    def build_context(self, task: str, relevant_files: List[str]) -> str:
        """Build full, structured prompt context for a given task."""

        header = self._build_header(task)
        summary = self._build_summary()
        file_blocks = self._build_file_blocks(relevant_files)
        import_graph = self._build_import_graph(relevant_files)

        full_context = "\n".join([
            header,
            summary,
            import_graph,
            file_blocks,
        ])

        # Soft token safety: trim if too large
        est = self.estimate_tokens(full_context)
        if est > self.max_total_tokens:
            full_context = self._truncate_context(full_context, est)

        return full_context

    def estimate_tokens(self, text: str) -> int:
        """
        Lightweight token estimation using 4:1 heuristic.
        Avoids external dependencies.
        """
        words = text.split()
        return max(1, int(len(words) * 1.33))  # Slightly closer to modern LLM tokenization

    # ============================================================
    # INTERNAL – HEADER, SUMMARY
    # ============================================================

    def _build_header(self, task: str) -> str:
        safe_task = task.strip()
        return textwrap.dedent(f"""
        ============================================================
        SOVR CONTEXT PACKAGE v2.0
        ============================================================
        TASK:
          {safe_task}

        Notes:
          - This context includes domain-aware import structure.
          - No execution of user code is permitted.
          - Only generate patches using the existing patch format.
        ============================================================
        """)

    def _build_summary(self) -> str:
        stats = self.indexer.get_stats()
        domains = stats.get("domains", {})

        return textwrap.dedent(f"""
        PROJECT SUMMARY:
          Root:          {stats.get('root')}
          Total Files:   {stats.get('total_files')}
          Total Lines:   {stats.get('total_lines')}
          Classes:       {stats.get('total_classes')}
          Functions:     {stats.get('total_functions')}
          Index Time:    {stats.get('index_time')}s

          Domain Distribution:
            {self._format_domains(domains)}

        ============================================================
        """)

    def _format_domains(self, domains: Dict[str, int]) -> str:
        if not domains:
            return "No domains detected."

        longest = max(len(k) for k in domains.keys())
        lines = []
        for k, v in sorted(domains.items()):
            lines.append(f"{k.ljust(longest)} : {v}")
        return "\n            ".join(lines)

    # ============================================================
    # FILE BLOCKS – PER-FILE SUMMARIES + SNIPPETS
    # ============================================================

    def _build_file_blocks(self, relevant_files: List[str]) -> str:
        """
        Build context blocks for each relevant file.
        Includes:
            - relative path
            - module name
            - imports
            - classes
            - functions
            - docstring (shortened)
            - code snippet (truncated)
        """
        if not relevant_files:
            return "NO RELEVANT FILES SELECTED.\n"

        blocks = ["RELEVANT FILES:"]
        count = 0

        for rel_path in relevant_files:
            if count >= self.max_files:
                break

            info = self.indexer.get_file_info(rel_path)
            if not info:
                continue

            block = self._build_single_file_block(rel_path, info)
            blocks.append(block)
            # TODO: Consider using list.append() instead of +=

        blocks.append("\n============================================================\n")
        return "\n".join(blocks)

    def _build_single_file_block(self, rel_path: str, info: Dict[str, Any]) -> str:
        module = info.get("module", "")
        imports = ", ".join(info.get("imports", []))
        classes = ", ".join(info.get("classes", []))
        functions = ", ".join(info.get("functions", []))
        doc = self._short_doc(info.get("docstring") or "")

        snippet = self._safe_snippet(info.get("content") or "")

        return textwrap.dedent(f"""
        ------------------------------------------------------------
        FILE: {rel_path}
        MODULE: {module}

        Imports:   {imports or 'None'}
        Classes:   {classes or 'None'}
        Functions: {functions or 'None'}

        Docstring:
        {doc or 'None'}

        Code Snippet (truncated):
        {snippet}
        ------------------------------------------------------------
        """)

    def _short_doc(self, doc: str, max_len: int = 240) -> str:
        """Truncate long docstrings safely."""
        doc = doc.strip()
        if not doc:
            return ""
        if len(doc) <= max_len:
            return doc
        return doc[:max_len] + "..."

    def _safe_snippet(self, content: str) -> str:
        """
        Return the first N lines of content without risking a runaway block.
        """
        lines = content.splitlines()
        if len(lines) > self.max_snippet_lines:
            lines = lines[:self.max_snippet_lines]
            lines.append("\n# [SNIPPET TRUNCATED]\n")
        return "\n".join(lines)

    # ============================================================
    # IMPORT GRAPH
    # ============================================================

    def _build_import_graph(self, paths: List[str]) -> str:
        graph = self.indexer.get_import_graph(paths)
        if not graph:
            return "NO IMPORT GRAPH AVAILABLE\n"

        lines = ["IMPORT GRAPH:"]
        for rel_path, targets in graph.items():
            if not targets:
                continue
            lines.append(f"  {rel_path}:")
            for t in sorted(targets):
                lines.append(f"    - {t}")
        lines.append("\n============================================================\n")
        return "\n".join(lines)

    # ============================================================
    # TRUNCATION LOGIC
    # ============================================================

    def _truncate_context(self, text: str, token_count: int) -> str:
        """
        Soft truncate context if over token limit.
        Strategy:
         1. Keep header
         2. Keep project summary
         3. Keep import graph
         4. Trim file blocks
        """
        ratio = self.max_total_tokens / max(token_count, 1)
        lines = text.splitlines()
        keep = max(50, int(len(lines) * ratio))

        truncated = "\n".join(lines[:keep])
        # TODO: Consider using list.append() instead of +=
        return truncated


# ============================================================
# LOCAL MANUAL TESTING
# ============================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python context_builder.py <root> <query>")
        raise SystemExit(1)

    root = sys.argv[1]
    query = " ".join(sys.argv[2:])

    idx = CodebaseIndexer(root)
    idx.index()

    relevant = idx.find_relevant_files(query, max_files=8)
    builder = ContextBuilder(idx)
    ctx = builder.build_context(query, relevant)

    print(ctx)
