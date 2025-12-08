#!/usr/bin/env python3
"""
memory_grid.py – SOVR Model-3 Memory Grid v3.0
----------------------------------------------

The Memory Grid is the *unified memory surface* for SOVR:

    • Sits on top of:
        - ProjectMemory (historical + patterns)
        - TemporalIntelligence (commit history, churn, recency)
        - OracleAnalyzer (static health)
        - ImpactAnalyzer (risk + feature mapping)
        - CodebaseIndexer (symbol + file map)

    • Provides:
        - Hotspot discovery (files that matter most)
        - File-level memory profiles (what do we know about X?)
        - Agent context bundles for Dev-Nuclear / ForgeAgent / ExpertAssistant
        - Event logging convenience wrappers into ProjectMemory
        - Safe, PII-free, crash-proof access to all layers

Design guarantees:
    ✓ Never crashes Dev-Nuclear (all integrations are fail-open)
    ✓ Never stores or processes PII directly (ProjectMemory already filters)
    ✓ Root-scoped: everything is bound to a project_root
    ✓ Quiet-mode safe: zero prints unless quiet=False and CLI mode

This module does NOT talk to LLMs directly.
It only aggregates, fuses, and exposes memory signals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any


# ======================================================================
# DATA STRUCTURES
# ======================================================================

@dataclass
class FileHotspot:
    file_path: str
    impact_score: float = 0.0
    churn_score: float = 0.0
    oracle_score: float = 0.0
    corrections: int = 0
    features: List[str] = field(default_factory=list)


@dataclass
class FileMemoryProfile:
    file_path: str
    impact_score: float
    churn_score: float
    oracle_criticals: int
    oracle_warnings: int
    corrections: int
    features: List[str]
    recent_decisions: List[str]
    notes: List[str]


@dataclass
class AgentContext:
    """
    Lightweight bundle the Dev-Agents / Forge / ExpertAssistant can consume.

    This is deliberately small — just enough to condition other modules,
    not a full text context.
    """
    project_root: str
    task: str
    hotspot_files: List[FileHotspot]
    key_decisions: List[str]
    preferences: Dict[str, Any]
    global_risk: float
    notes: List[str]


# ======================================================================
# MEMORY GRID
# ======================================================================

class MemoryGrid:
    """
    Unified memory façade for SOVR.

    Typical usage:

        grid = MemoryGrid(project_root=".")
        ctx = grid.build_agent_context(task="Refactor ForgeAgent error handling")
        hotspots = grid.get_hotspots(limit=10)
        profile = grid.get_file_profile("app/forge_agent.py")

    This class is intentionally *read-heavy* and side-effect-light.
    All durable writes are delegated to ProjectMemory.
    """

    def __init__(
        self,
        project_root: str,
        project_memory=None,
        temporal=None,
        oracle=None,
        impact=None,
        indexer=None,
        quiet: bool = True,
    ):
        self.root = Path(project_root).resolve()
        self.quiet = quiet

        # Lazy wiring – if not injected, best-effort import + instantiate.
        self.memory = project_memory or self._safe_init_project_memory()
        self.temporal = temporal or self._safe_init_temporal()
        self.oracle = oracle or self._safe_init_oracle()
        self.impact = impact or self._safe_init_impact(indexer)
        self.indexer = indexer or self._safe_init_indexer()

    # ------------------------------------------------------------------
    # Safe initializers
    # ------------------------------------------------------------------

    def _safe_init_project_memory(self):
        try:
            from app.project_memory import ProjectMemory  # type: ignore
            return ProjectMemory(self.root)
        except Exception as e:
            if not self.quiet:
                print(f"[WARN] ProjectMemory init failed: {e}")
            return None

    def _safe_init_temporal(self):
        try:
            from app.temporal_inteligence import TemporalIntelligence  # type: ignore
            return TemporalIntelligence(self.root)
        except Exception as e:
            if not self.quiet:
                print(f"[WARN] TemporalIntelligence init failed: {e}")
            return None

    def _safe_init_oracle(self):
        try:
            from app.oracle_analyzer import OracleAnalyzer  # type: ignore
            return OracleAnalyzer(self.root)
        except Exception as e:
            if not self.quiet:
                print(f"[WARN] OracleAnalyzer init failed: {e}")
            return None

    def _safe_init_impact(self, indexer):
        try:
            from app.impact_analyzer import ImpactAnalyzer  # type: ignore
            return ImpactAnalyzer(
                project_root=str(self.root),
                indexer=indexer,
                oracle=self.oracle,
                temporal=self.temporal,
                memory=self.memory,
                quiet=True,
            )
        except Exception as e:
            if not self.quiet:
                print(f"[WARN] ImpactAnalyzer init failed: {e}")
            return None

    def _safe_init_indexer(self):
        try:
            from app.codebase_indexer import CodebaseIndexer  # type: ignore
            idx = CodebaseIndexer(str(self.root), quiet=True)
            idx.index()
            return idx
        except Exception as e:
            if not self.quiet:
                print(f"[WARN] CodebaseIndexer init failed: {e}")
            return None

    # ==================================================================
    # HOTSPOT DISCOVERY
    # ==================================================================

    def get_hotspots(self, limit: int = 20) -> List[FileHotspot]:
        """
        Return a list of the most “interesting” files in the project:
            • high risk from ImpactAnalyzer
            • high churn from TemporalIntelligence
            • critical static issues from Oracle
            • high correction density from ProjectMemory
        """
        hotspots: Dict[str, FileHotspot] = {}

        # 1) ImpactAnalyzer – primary signal
        if self.impact:
            try:
                summary = self.impact._analyze_all_files()  # internal but safe here
                for fi in summary.files:
                    fh = hotspots.setdefault(
                        fi.file_path,
                        FileHotspot(file_path=fi.file_path, features=fi.features),
                    )
                    fh.impact_score = fi.risk_score
                    fh.features = fi.features
            except Exception:
                pass

        # 2) Temporal – churn
        if self.temporal:
            try:
                stats = self.temporal.get_stats()
                # If TI exposes a file-level churn API, use it; else approximate
                for path in list(hotspots.keys()):
                    try:
                        history = self.temporal.get_file_history(path)
                    except Exception:
                        continue
                    if not history:
                        continue
                    churn = min(20.0, float(len(history)))
                    hotspots[path].churn_score = churn
            except Exception:
                pass

        # 3) Oracle – static criticals
        oracle_map: Dict[str, int] = {}
        if self.oracle:
            try:
                report = self.oracle.run_full_analysis()
                for issue in report.issues:
                    if issue.file_path not in hotspots:
                        hotspots.setdefault(
                            issue.file_path,
                            FileHotspot(file_path=issue.file_path),
                        )
                    if issue.severity == "CRITICAL":
                        oracle_map[issue.file_path] = oracle_map.get(issue.file_path, 0) + 1
                for path, count in oracle_map.items():
                    hotspots[path].oracle_score = float(count * 10)
            except Exception:
                pass

        # 4) ProjectMemory – correction hotspots
        if self.memory and getattr(self.memory, "corrections", None):
            try:
                for corr in self.memory.corrections:
                    path = getattr(corr, "file_path", None)
                    if not path:
                        continue
                    fh = hotspots.setdefault(
                        path,
                        FileHotspot(file_path=path),
                    )
                    fh.corrections += 1
            except Exception:
                pass

        # Score sorting: simple weighted sum
        def total(h: FileHotspot) -> float:
            return (
                h.impact_score
                + h.churn_score * 1.5
                + h.oracle_score * 2.0
                + float(h.corrections) * 5.0
            )

        ranked = sorted(hotspots.values(), key=total, reverse=True)
        return ranked[:limit]

    # ==================================================================
    # FILE PROFILE
    # ==================================================================

    def get_file_profile(self, rel_path: str) -> FileMemoryProfile:
        """
        Build a rich profile for a single file.
        `rel_path` is relative to project root (POSIX style).
        """
        path = rel_path.replace("\\", "/")

        impact_score = 0.0
        features: List[str] = []
        churn_score = 0.0
        oracle_crit = 0
        oracle_warn = 0
        corrections = 0
        notes: List[str] = []

        # Impact
        if self.impact:
            try:
                summary = self.impact.analyze_files([path])
                for fi in summary.files:
                    if fi.file_path == path:
                        impact_score = fi.risk_score
                        features = fi.features
                        notes.extend(fi.reasons)
            except Exception:
                pass

        # Temporal
        if self.temporal:
            try:
                history = self.temporal.get_file_history(path)
                if history:
                    churn_score = float(len(history))
                    notes.append(f"Temporal: {len(history)} commits in file history.")
            except Exception:
                pass

        # Oracle
        if self.oracle:
            try:
                report = self.oracle.run_full_analysis()
                for issue in report.issues:
                    if issue.file_path != path:
                        continue
                    if issue.severity == "CRITICAL":
                        oracle_crit += 1
                    elif issue.severity == "WARNING":
                        oracle_warn += 1
            except Exception:
                pass

        # Memory corrections
        if self.memory and getattr(self.memory, "corrections", None):
            try:
                hits = [
                    c for c in self.memory.corrections
                    if getattr(c, "file_path", "") == path
                ]
                corrections = len(hits)
                if corrections:
                    notes.append(f"Memory: {corrections} correction events for this file.")
            except Exception:
                pass

        # Related decisions
        decisions: List[str] = []
        if self.memory and hasattr(self.memory, "latest_decisions"):
            try:
                decisions = self.memory.latest_decisions(limit=5)
            except Exception:
                decisions = []

        return FileMemoryProfile(
            file_path=path,
            impact_score=impact_score,
            churn_score=churn_score,
            oracle_criticals=oracle_crit,
            oracle_warnings=oracle_warn,
            corrections=corrections,
            features=features,
            recent_decisions=decisions,
            notes=notes,
        )

    # ==================================================================
    # AGENT CONTEXT
    # ==================================================================

    def build_agent_context(
        self,
        task: str,
        focus_files: Optional[List[str]] = None,
        hotspot_limit: int = 10,
    ) -> AgentContext:
        """
        Build a fused context bundle for Dev-Nuclear / ForgeAgent / ExpertAssistant.

        This is NOT the full LLM prompt – it's the structured memory payload
        that other modules can then serialize into text or JSON.
        """
        # Hotspots scoped either globally or to given files
        if focus_files:
            normalized = [f.replace("\\", "/") for f in focus_files]
            hotspots = self._hotspots_from_files(normalized)
        else:
            hotspots = self.get_hotspots(limit=hotspot_limit)

        # Key decisions + prefs
        decisions: List[str] = []
        prefs: Dict[str, Any] = {}
        notes: List[str] = []

        if self.memory:
            if hasattr(self.memory, "latest_decisions"):
                try:
                    decisions = self.memory.latest_decisions(limit=10)
                except Exception:
                    decisions = []
            prefs = getattr(self.memory, "preferences", {}) or {}

        global_risk = 0.0
        if self.impact:
            try:
                global_risk = self.impact.calculate_total_risk()
            except Exception:
                global_risk = 0.0

        # Small extra notes
        if self.temporal:
            try:
                stats = self.temporal.get_stats()
                notes.append(f"Temporal: {stats.get('total_commits', 0)} total commits.")
            except Exception:
                pass

        if self.oracle:
            try:
                rep = self.oracle.run_full_analysis()
                crit = sum(i.severity == "CRITICAL" for i in rep.issues)
                notes.append(f"Oracle: {crit} critical issues across project.")
            except Exception:
                pass

        # Semantic context
        if self.memory and hasattr(self.memory, 'search_events_semantic'):
            try:
                similar = self.memory.search_events_semantic(task, top_k=3)
                if similar:
                    notes.append(f"Memory: {len(similar)} semantically related past events found.")
            except Exception:
                pass

        return AgentContext(
            project_root=str(self.root),
            task=task,
            hotspot_files=hotspots,
            key_decisions=decisions,
            preferences=prefs,
            global_risk=global_risk,
            notes=notes,
        )

    def _hotspots_from_files(self, files: List[str]) -> List[FileHotspot]:
        """Build hotspot objects only for given files (used when patch targets are known)."""
        out: List[FileHotspot] = []
        for f in files:
            profile = self.get_file_profile(f)
            out.append(
                FileHotspot(
                    file_path=profile.file_path,
                    impact_score=profile.impact_score,
                    churn_score=profile.churn_score,
                    oracle_score=float(profile.oracle_criticals * 10),
                    corrections=profile.corrections,
                    features=profile.features,
                )
            )
        # sort by impact score descending
        out.sort(key=lambda h: h.impact_score, reverse=True)
        return out

    # ==================================================================
    # EVENT LOGGING SHORTCUTS
    # ==================================================================

    def log_event(self, kind: str, payload: dict, source: str = "memory_grid"):
        """
        Convenience wrapper around ProjectMemory.log_event (if available).
        """
        if not self.memory or not hasattr(self.memory, "log_event"):
            return
        try:
            self.memory.log_event(kind=kind, payload=payload, source=source)
        except Exception:
            pass

    def log_patch_outcome(
        self,
        task: str,
        patch_files: Dict[str, str],
        success: bool,
        simulation_result: Optional[Any] = None,
    ):
        """Log a patch success/failure into ProjectMemory."""
        if not self.memory:
            return

        payload = {
            "task": task,
            "files": list(patch_files.keys()),
            "success": success,
        }

        if simulation_result:
            payload["simulation"] = {
                "success": simulation_result.success,
                "errors": simulation_result.errors,
                "warnings": simulation_result.warnings,
                "oracle": simulation_result.oracle_impact,
                "temporal": simulation_result.temporal_score,
                "performance_delta": simulation_result.performance_delta,
            }

        try:
            if success and hasattr(self.memory, "log_patch_success"):
                self.memory.log_patch_success(
                    task=task,
                    patches=patch_files,
                    oracle=(simulation_result.oracle_impact if simulation_result else None),
                    temporal=(simulation_result.temporal_score if simulation_result else None),
                )
            elif not success and hasattr(self.memory, "log_patch_failure"):
                self.memory.log_patch_failure(
                    task=task,
                    patches=patch_files,
                    errors=(simulation_result.errors if simulation_result else []),
                    warnings=(simulation_result.warnings if simulation_result else []),
                    output=(simulation_result.test_output if simulation_result else ""),
                )
            else:
                # fallback generic event
                self.log_event(kind="patch_outcome", payload=payload)
        except Exception:
            pass


# ======================================================================
# CLI (optional manual inspection)
# ======================================================================

if __name__ == "__main__":
    import json
    import sys

    root = sys.argv[1] if len(sys.argv) > 1 else "."
    grid = MemoryGrid(root, quiet=False)

    ctx = grid.build_agent_context(task="inspect project memory grid")
    hotspots = grid.get_hotspots(limit=10)

    print("=== Memory Grid – Agent Context ===")
    print(json.dumps({
        "project_root": ctx.project_root,
        "task": ctx.task,
        "global_risk": ctx.global_risk,
        "decisions": ctx.key_decisions,
        "preferences": ctx.preferences,
        "notes": ctx.notes,
        "hotspots": [
            {
                "file_path": h.file_path,
                "impact": h.impact_score,
                "churn": h.churn_score,
                "oracle": h.oracle_score,
                "corrections": h.corrections,
                "features": h.features,
            }
            for h in hotspots
        ],
    }, indent=2))
