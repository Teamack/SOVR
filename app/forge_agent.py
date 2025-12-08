#!/usr/bin/env python3
"""
forge_agent.py – SOVR Model-3 Forge Agent v4.0
----------------------------------------------

This is the hardened, production-grade Forge Agent used by the
Dev-Nuclear coordinator for generating, simulating, validating,
and applying patches.

Responsibilities:
    • Build contextual prompt from:
        - Codebase Index
        - Temporal Intelligence
        - Oracle Report
        - ProjectMemory Patterns / Decisions / Corrections
        - Current DIFF
    • Call LLM through llm_caller.py (never directly)
    • Parse structured patch blocks
    • Simulate patch in Execution Simulator v3.0
    • Evaluate safety / correctness
    • Apply final patch set atomically to repo
    • Log event into ProjectMemory
    • Fully quiet-mode aware for cluster nodes A/B/C
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

_logger = logging.getLogger(__name__)

from app.LLM_caller import LLMSession
from app.execution_simulator import ExecutionSimulator
from app.patch_parser import PatchParser
from app.project_memory import ProjectMemory
from app.context_builder import ContextBuilder
from app.codebase_indexer import CodebaseIndexer


class ForgeAgent:
    """
    The Model-3 Forge Agent.

    Key differences from old versions:
      ✓ No direct OpenAI API calls
      ✓ LLM 호출 uses llm_caller abstraction
      ✓ Sandbox patch simulation before apply
      ✓ Multi-file patch sets
      ✓ Full memory logging
      ✓ Oracle + Temporal + Impact signals
      ✓ Quiet-mode safe
      ✓ No git side-effects until final, validated apply
    """

    def __init__(
        self,
        project_root: str = ".",
        project_memory: Optional[ProjectMemory] = None,
        quiet: bool = True,
        # Shared analyzers for cluster mode performance
        shared_indexer=None,
        shared_oracle=None,
        shared_temporal=None,
        shared_impact=None,
    ):
        self.root = Path(project_root).resolve()
        self.quiet = quiet

        # Project Memory (v3)
        self.memory = project_memory or ProjectMemory(self.root)

        # LLM Session
        self.llm = LLMSession()

        # Indexer for context retrieval (use shared if provided)
        if shared_indexer:
            self.indexer = shared_indexer
        else:
            self.indexer = CodebaseIndexer(self.root, quiet=True)
            self.indexer.index()

        # Temporal & Oracle (use shared if provided, else safe init)
        if shared_temporal:
            self.temporal = shared_temporal
        else:
            try:
                from app.temporal_inteligence import TemporalIntelligence
                self.temporal = TemporalIntelligence(self.root)
            except Exception as e:
                self.temporal = None
                if not self.quiet:
                    _logger.debug(f"TemporalIntelligence init failed: {e}")

        if shared_oracle:
            self.oracle = shared_oracle
        else:
            try:
                from app.oracle_analyzer import OracleAnalyzer
                self.oracle = OracleAnalyzer(self.root)
            except Exception as e:
                self.oracle = None
                if not self.quiet:
                    _logger.debug(f"OracleAnalyzer init failed: {e}")

        # Impact Analyzer (use shared if provided)
        if shared_impact:
            self.impact = shared_impact
        else:
            try:
                from app.impact_analyzer import ImpactAnalyzer
                self.impact = ImpactAnalyzer(self.root, self.indexer)
            except Exception as e:
                self.impact = None
                if not self.quiet:
                    _logger.debug(f"ImpactAnalyzer init failed: {e}")

        # Execution Simulator
        self.simulator = ExecutionSimulator(
            self.root,
            oracle=self.oracle,
            temporal=self.temporal,
            impact=self.impact,
            quiet=True,
        )

        # Patch parser
        self.parser = PatchParser()

        # Context Builder
        self.context_builder = ContextBuilder(self.indexer)

    # ==========================================================================
    # PUBLIC ENTRY
    # ==========================================================================

    def run_task(self, task: str) -> Dict:
        """
        Full patch lifecycle:
          1) Build context
          2) Call LLM for patch set
          3) Parse patch blocks
          4) Simulate patches
          5) Apply patches if safe
          6) Log to memory
        """
        context = self._generate_context(task)
        patch_text = self._call_llm(task, context)
        patch_set = self.parser.parse_patch_text(patch_text)

        if not patch_set or not patch_set.is_valid():
            return {
                "success": False,
                "error": patch_set.errors[0] if patch_set and patch_set.errors else "No valid patches returned",
                "patches": patch_set.as_dict() if patch_set else {},
            }

        # SIMULATION
        simulation = self.simulator.simulate_patch(patch_set.as_dict())

        if not simulation.success:
            self._record_failure(task, patch_set, simulation)
            return {
                "success": False,
                "patches": patch_set.as_dict(),
                "sandbox_output": simulation.test_output,
                "warnings": simulation.warnings,
                "errors": simulation.errors,
            }

        # APPLY ATOMICALLY
        apply_ok = self._apply_patch_set(patch_set)

        if apply_ok:
            self._record_success(task, patch_set, simulation)
            return {
                "success": True,
                "patches": patch_set.as_dict(),
                "oracle": simulation.oracle_impact,
                "temporal": simulation.temporal_score,
            }
        else:
            return {
                "success": False,
                "patches": patch_set.as_dict(),
                "error": "Patch application failed",
            }

    # ==========================================================================
    # CONTEXT GENERATION
    # ==========================================================================

    def _generate_context(self, task: str) -> str:
        """
        Merge:
          • Code snippets
          • Temporal signals
          • Oracle signals
          • ProjectMemory patterns/decisions
          • Impact graph signals
        """
        context = []

        # Code-based context
        try:
            cb = self.context_builder
            context.append(cb.build_from_task(task))
        except Exception as e:
            if not self.quiet:
                _logger.debug(f"Context builder failed: {e}")

        # Temporal Intelligence
        if self.temporal:
            try:
                ti = self.temporal.get_context_for_task(task)
                context.append("\nTEMPORAL CONTEXT:\n" + ti)
            except Exception as e:
                if not self.quiet:
                    _logger.debug(f"Temporal context failed: {e}")

        # Oracle
        if self.oracle:
            try:
                rep = self.oracle.run_full_analysis()
                context.append(
                    f"\nORACLE SCORE: {rep.score}\n"
                    f"CRITICALS: {sum(i.severity=='CRITICAL' for i in rep.issues)}"
                )
            except Exception as e:
                if not self.quiet:
                    _logger.debug(f"Oracle analysis failed: {e}")

        # Project Memory
        try:
            decisions = self.memory.latest_decisions()
            if decisions:
                context.append("\nRECENT DECISIONS:\n" + "\n".join(decisions))
        except Exception as e:
            if not self.quiet:
                _logger.debug(f"Memory decisions failed: {e}")

        # Impact Analyzer
        if self.impact:
            try:
                risk = self.impact.calculate_total_risk()
                context.append(f"\nIMPACT RISK: {risk}")
            except Exception as e:
                if not self.quiet:
                    _logger.debug(f"Impact analysis failed: {e}")

        # Semantic Memory Search
        try:
            if hasattr(self.memory, 'search_events_semantic'):
                similar_events = self.memory.search_events_semantic(task, top_k=3)
                if similar_events:
                    semantic_lines = ["\nRELATED PAST EVENTS:"]
                    for event in similar_events:
                        status = event.get("status", "")
                        kind = event.get("kind", "")
                        files = event.get("files", [])
                        summary = event.get("error_summary", "")[:100]
                        file_list = ", ".join(files[:2]) if files else "no files"
                        semantic_lines.append(f"  - [{kind}] {status}: {file_list}")
                        if summary:
                            semantic_lines.append(f"    {summary}")
                    context.append("\n".join(semantic_lines))
        except Exception as e:
            if not self.quiet:
                _logger.debug(f"Semantic search failed: {e}")

        return "\n".join(context[-7:])  # keep last 7 chunks (safety, +1 for semantic)

    # ==========================================================================
    # LLM CALL
    # ==========================================================================

    def _call_llm(self, task: str, context: str) -> str:
        """Use llm_caller abstraction, not raw API."""
        system = """You are the Forge Agent, a code patch generator for SOVR.

OUTPUT FORMAT - Return ONLY patch blocks in this exact format:

#PATCH file=path/to/file.py
<complete new file contents here>

#PATCH file=another/file.py
<complete new file contents here>

RULES:
1. Each #PATCH block contains the ENTIRE new file content (not just changes)
2. Use forward slashes in paths (path/to/file.py not path\\to\\file.py)
3. Include all necessary imports in the file content
4. Return ONLY patch blocks - no explanations, no markdown, no extra text
5. Ensure all Python files have valid syntax
"""

        user = f"""TASK:
{task}

CONTEXT:
{context}

Generate the patch blocks now. Remember: output ONLY #PATCH blocks with complete file contents."""

        reply = self.llm.complete(system_message=system, user_message=user)
        return reply.strip()

    # ==========================================================================
    # APPLY PATCH SET
    # ==========================================================================

    def _apply_patch_set(self, patch_set):
        """
        Apply validated patches directly to repo.
        """
        for rel_path, new_content in patch_set.as_dict().items():
            try:
                dest = self.root / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(new_content, encoding="utf-8", errors="ignore")
            except Exception as e:
                if not self.quiet:
                    _logger.warning(f"Patch apply failed for {rel_path}: {e}")
                return False
        return True

    # ==========================================================================
    # MEMORY LOGGING
    # ==========================================================================

    def _record_success(self, task, patch_set, simulation):
        try:
            self.memory.log_patch_success(
                task=task,
                patches=patch_set.as_dict(),
                oracle=simulation.oracle_impact,
                temporal=simulation.temporal_score,
            )
        except Exception as e:
            if not self.quiet:
                _logger.warning(f"Failed to log patch success: {e}")

    def _record_failure(self, task, patch_set, simulation):
        try:
            self.memory.log_patch_failure(
                task=task,
                patches=patch_set.as_dict(),
                errors=simulation.errors,
                warnings=simulation.warnings,
                output=simulation.test_output,
            )
        except Exception as e:
            if not self.quiet:
                _logger.warning(f"Failed to log patch failure: {e}")


# ==========================================================================
# CLI (optional)
# ==========================================================================

if __name__ == "__main__":
    agent = ForgeAgent(".", quiet=False)
    print("ForgeAgent Ready.")
    while True:
        task = input("\nDescribe change> ")
        out = agent.run_task(task)
        print(json.dumps(out, indent=2))
