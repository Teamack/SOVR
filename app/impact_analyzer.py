#!/usr/bin/env python3
"""
impact_analyzer.py – SOVR Model-3 Hybrid Impact Analyzer v3.0
-------------------------------------------------------------

Hybrid mode (Option C):
    • Standard Model-3 capabilities:
        - Static dependency graph (root-down)
        - Risk scoring per file
        - Business/feature tagging
        - Project-wide total risk
    • Enterprise-lite enhancements:
        - Temporal Intelligence integration (churn, recency)
        - Oracle integration (critical issues, warnings)
        - ProjectMemory integration (correction hotspots)
        - Patch/file-targeted impact summaries

Design goals:
    ✓ Hardened: all external calls are wrapped, never crash Dev-Nuclear
    ✓ Root-scoped: analyzes the project_root passed in, not SOVR’s own location
    ✓ Quiet-mode aware: no printing in quiet=True
    ✓ Git-agnostic: uses filesystem + optional Temporal for history
    ✓ Ready for ExecutionSimulator & ForgeAgent integration
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set


# ======================================================================
# DATA STRUCTURES
# ======================================================================

@dataclass
class FileImpact:
    file_path: str
    risk_score: float
    reasons: List[str]
    features: List[str]


@dataclass
class ImpactSummary:
    total_risk: float
    files: List[FileImpact]
    high_risk_files: List[FileImpact]
    medium_risk_files: List[FileImpact]
    low_risk_files: List[FileImpact]


# ======================================================================
# IMPACT ANALYZER – HYBRID MODE
# ======================================================================

class ImpactAnalyzer:
    """
    Hybrid, hardened impact analyzer for SOVR Model-3.

    It can be used in two main ways:
      • Project-level risk → calculate_total_risk()
      • Patch/file-level risk → analyze_files([...])

    Integrations (all optional, fail-open):
      • TemporalIntelligence (commit churn / recency)
      • OracleAnalyzer (critical warnings / code health)
      • ProjectMemory (correction hotspots)
    """

    def __init__(
        self,
        project_root: str,
        indexer=None,
        oracle=None,
        temporal=None,
        memory=None,
        quiet: bool = True,
    ):
        self.root = Path(project_root).resolve()
        self.indexer = indexer      # CodebaseIndexer (optional, not required)
        self.oracle = oracle        # OracleAnalyzer (optional)
        self.temporal = temporal    # TemporalIntelligence (optional)
        self.memory = memory        # ProjectMemory (optional)
        self.quiet = quiet

        # Dependency graph: file -> set of imported module/file tokens
        self.dependency_graph: Dict[str, Set[str]] = {}

        # Reverse dependency graph: file -> set of files that import it
        self.reverse_dependencies: Dict[str, Set[str]] = {}

        # Business/feature tags per file
        self.feature_map: Dict[str, List[str]] = {}

        # Cached last summary
        self._last_summary: Optional[ImpactSummary] = None

        # Build static picture once; cheap enough for mid-sized repos
        self._build_static_view()

    # ==================================================================
    # PUBLIC API
    # ==================================================================

    def calculate_total_risk(self) -> float:
        """
        Compute an overall risk score for the project.

        This is relatively coarse-grained and intended for:
          • Oracle / Arbiter quick checks
          • Dev-Nuclear global context
        """
        summary = self._analyze_all_files()
        self._last_summary = summary
        return summary.total_risk

    def analyze_files(self, files: List[str]) -> ImpactSummary:
        """
        Compute detailed impact for a subset of files (e.g., patch targets).

        `files` are relative paths from project_root.
        """
        # Normalize paths to the representation we use internally
        norm = {self._normalize_path(f) for f in files}
        summary = self._analyze_subset(norm)
        return summary

    def last_summary(self) -> Optional[ImpactSummary]:
        """Return the last project-level summary, if any."""
        return self._last_summary

    # ==================================================================
    # STATIC VIEW CONSTRUCTION
    # ==================================================================

    def _build_static_view(self):
        """Build dependency graph + feature map from filesystem."""
        py_files = list(self._safe_scan_py_files())
        dep_graph: Dict[str, Set[str]] = {}
        features: Dict[str, List[str]] = {}

        for path in py_files:
            rel = self._normalize_path(path)
            dep_graph.setdefault(rel, set())
            features.setdefault(rel, [])

            try:
                text = path.read_text("utf-8", errors="ignore")
                tree = ast.parse(text, filename=str(path))
            except Exception:
                # Skip malformed files
                continue

            # Extract imports
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        dep_graph[rel].add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        dep_graph[rel].add(node.module.split(".")[0])

            # Extract rough "features" from filename + module-level docstring
            base_name = path.name.lower()
            file_tags = self._infer_feature_tags(base_name)
            docstring = ast.get_docstring(tree) or ""
            doc_tags = self._infer_feature_tags(docstring.lower())
            features[rel] = sorted(set(file_tags + doc_tags))

        # Build reverse dependency map
        rev: Dict[str, Set[str]] = {}
        for file_path, deps in dep_graph.items():
            for dep in deps:
                key = dep
                rev.setdefault(key, set()).add(file_path)

        self.dependency_graph = dep_graph
        self.reverse_dependencies = rev
        self.feature_map = features

    # ==================================================================
    # ANALYSIS CORE
    # ==================================================================

    def _analyze_all_files(self) -> ImpactSummary:
        """Analyze every file for a full-project summary."""
        files = list(self.dependency_graph.keys()) or [
            self._normalize_path(p) for p in self._safe_scan_py_files()
        ]
        return self._build_summary(files)

    def _analyze_subset(self, files: Set[str]) -> ImpactSummary:
        """Analyze only the files in `files` (relative paths)."""
        existing = [f for f in files if f in self.dependency_graph]
        # If some files are new/unknown (fresh patches), add skeleton entries
        for f in files:
            if f not in self.dependency_graph:
                self.dependency_graph.setdefault(f, set())
                self.feature_map.setdefault(f, [])
        return self._build_summary(list(files))

    def _build_summary(self, file_paths: List[str]) -> ImpactSummary:
        file_impacts: List[FileImpact] = []

        for rel in file_paths:
            impact = self._score_file(rel)
            file_impacts.append(impact)

        # Aggregate
        total = sum(fi.risk_score for fi in file_impacts)

        high = [f for f in file_impacts if f.risk_score >= 70]
        med = [f for f in file_impacts if 30 <= f.risk_score < 70]
        low = [f for f in file_impacts if f.risk_score < 30]

        # Normalize total risk to something bounded
        normalized = min(100.0, total / max(1, len(file_impacts)))

        return ImpactSummary(
            total_risk=normalized,
            files=file_impacts,
            high_risk_files=high,
            medium_risk_files=med,
            low_risk_files=low,
        )

    # ==================================================================
    # FILE RISK SCORING
    # ==================================================================

    def _score_file(self, rel_path: str) -> FileImpact:
        score = 0.0
        reasons: List[str] = []
        features = self.feature_map.get(rel_path, [])

        # 1) Dependency centrality – how many files depend on this module token
        module_token = self._module_token_from_path(rel_path)
        dependents = self.reverse_dependencies.get(module_token, set())
        dep_count = len(dependents)

        if dep_count >= 10:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"High dependency centrality: {dep_count} files import this module.")
        elif dep_count >= 5:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Moderate dependency centrality: {dep_count} files import this module.")
        elif dep_count >= 2:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Some dependency centrality: {dep_count} files import this module.")

        # 2) Feature criticality – core subsystems like auth, payment, orchestration
        critical_tags = {"auth", "login", "payment", "billing", "orchestration", "coordinator", "nuclear", "forge"}
        if any(tag in critical_tags for tag in features):
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Critical feature tags: {', '.join(sorted(set(features) & critical_tags))}")

        # 3) Temporal churn – frequent changes / recent changes
        churn_score, churn_reasons = self._temporal_risk(rel_path)
        # TODO: Consider using list.append() instead of +=
        reasons.extend(churn_reasons)

        # 4) Oracle signals – static issues in this file
        oracle_score, oracle_reasons = self._oracle_risk(rel_path)
        # TODO: Consider using list.append() instead of +=
        reasons.extend(oracle_reasons)

        # 5) Correction hotspots – ProjectMemory corrections touching this file
        corr_score, corr_reasons = self._memory_risk(rel_path)
        # TODO: Consider using list.append() instead of +=
        reasons.extend(corr_reasons)

        # Clamp score
        score = max(0.0, min(100.0, score))
        return FileImpact(file_path=rel_path, risk_score=score, reasons=reasons, features=features)

    # ==================================================================
    # TEMPORAL RISK
    # ==================================================================

    def _temporal_risk(self, rel_path: str) -> (float, List[str]):
        if not self.temporal:
            return 0.0, []

        reasons: List[str] = []
        score = 0.0

        try:
            history = self.temporal.get_file_history(rel_path)
        except Exception:
            return 0.0, []

        if not history:
            return 0.0, []

        # history is newest-first in our Temporal implementation
        commits = history
        commit_count = len(commits)

        if commit_count > 50:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"High commit count ({commit_count}) suggests long-lived, complex file.")

        # Recent churn: number of commits in last 7 days
        now = datetime.now()
        recent = [c for c in commits if isinstance(c.date, datetime) and (now - c.date) <= timedelta(days=7)]
        if len(recent) >= 5:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Rapid churn: {len(recent)} commits in last 7 days.")

        # Buggy commit messages: crude heuristic
        bug_words = ("fix", "bug", "issue", "crash", "error", "regression")
        bug_commits = [c for c in commits if any(w in c.message.lower() for w in bug_words)]
        if len(bug_commits) >= 3:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Bug history: {len(bug_commits)} bug-related commits.")

        return score, reasons

    # ==================================================================
    # ORACLE RISK
    # ==================================================================

    def _oracle_risk(self, rel_path: str) -> (float, List[str]):
        if not self.oracle:
            return 0.0, []

        reasons: List[str] = []
        score = 0.0

        try:
            report = self.oracle.run_full_analysis()
        except Exception:
            return 0.0, []

        # Filter issues for this file
        path_issues = [i for i in report.issues if i.file_path == rel_path]
        if not path_issues:
            return 0.0, []

        criticals = [i for i in path_issues if i.severity == "CRITICAL"]
        warns = [i for i in path_issues if i.severity == "WARNING"]

        if criticals:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"{len(criticals)} critical Oracle issues in this file.")
        if warns:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"{len(warns)} warning-level Oracle issues in this file.")

        return score, reasons

    # ==================================================================
    # MEMORY RISK
    # ==================================================================

    def _memory_risk(self, rel_path: str) -> (float, List[str]):
        if not self.memory:
            return 0.0, []

        reasons: List[str] = []
        score = 0.0

        corrections = getattr(self.memory, "corrections", None)
        if not corrections:
            return 0.0, []

        hits = [c for c in corrections if getattr(c, "file_path", "") == rel_path]
        count = len(hits)
        if count >= 5:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Frequent correction hotspot: {count} corrections logged for this file.")
        elif count >= 2:
            # TODO: Consider using list.append() instead of +=
            reasons.append(f"Some correction history: {count} corrections logged for this file.")

        return score, reasons

    # ==================================================================
    # UTILITIES
    # ==================================================================

    def _safe_scan_py_files(self):
        """Yield all safe, non-ignored .py files under the root."""
        IGNORE = {
            "__pycache__",
            ".git",
            ".devforge",
            "venv",
            ".venv",
            "env",
            "dist",
            "build",
            "node_modules",
            ".egg-info",
        }
        for path in self.root.rglob("*.py"):
            try:
                if any(part in IGNORE for part in path.parts):
                    continue
                yield path
            except Exception:
                continue

    def _infer_feature_tags(self, text: str) -> List[str]:
        """Crude but useful keyword-based feature tagging."""
        tags = set()
        keyword_map = {
            "auth": ["auth", "login", "logout", "signup", "jwt", "token"],
            "payment": ["payment", "billing", "invoice", "stripe", "paypal"],
            "orchestration": ["orchestrator", "coordinator", "scheduler", "pipeline"],
            "nuclear": ["dev_nuclear", "nuclear", "cluster", "arbiter"],
            "patching": ["patch", "patcher", "forge"],
            "security": ["security", "xss", "csrf", "encryption", "cipher"],
        }

        for tag, kws in keyword_map.items():
            if any(k in text for k in kws):
                tags.add(tag)

        return sorted(tags)

    def _normalize_path(self, path) -> str:
        """Normalize to relative POSIX-style path from root."""
        if isinstance(path, Path):
            rel = path.relative_to(self.root)
        else:
            rel = Path(path)
        return rel.as_posix()

    def _module_token_from_path(self, rel_path: str) -> str:
        """
        Convert a relative file path into a module token key used in reverse_dependencies.
        E.g. 'app/impact_analyzer.py' -> 'impact_analyzer'
        """
        return Path(rel_path).stem


# ======================================================================
# CLI (optional manual usage)
# ======================================================================

if __name__ == "__main__":
    import sys
    from app.temporal_inteligence import TemporalIntelligence  # type: ignore
    from app.oracle_analyzer import OracleAnalyzer             # type: ignore
    from app.project_memory import ProjectMemory               # type: ignore
    from app.codebase_indexer import CodebaseIndexer           # type: ignore

    root = sys.argv[1] if len(sys.argv) > 1 else "."
    print(f"[ImpactAnalyzer] Scanning: {root}")

    memory = None
    temporal = None
    oracle = None
    indexer = None

    try:
        memory = ProjectMemory(root)
    except Exception:
        pass

    try:
        temporal = TemporalIntelligence(root)
    except Exception:
        pass

    try:
        oracle = OracleAnalyzer(root)
    except Exception:
        pass

    try:
        indexer = CodebaseIndexer(root, quiet=True)
        indexer.index()
    except Exception:
        pass

    analyzer = ImpactAnalyzer(
        project_root=root,
        indexer=indexer,
        oracle=oracle,
        temporal=temporal,
        memory=memory,
        quiet=False,
    )

    total = analyzer.calculate_total_risk()
    print(f"Total project risk: {total:.2f}")

    last = analyzer.last_summary()
    if last:
        print(f"High-risk files: {len(last.high_risk_files)}")
        for fi in last.high_risk_files[:5]:
            print(f"  - {fi.file_path} (score={fi.risk_score:.1f})")
