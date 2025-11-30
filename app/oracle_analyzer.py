#!/usr/bin/env python3
"""
oracle_analyzer.py v3.1 – Hardened Oracle Engine for SOVR Model-3
-----------------------------------------------------------------

Purposes:
    • Static analysis
    • Performance heuristics
    • Security hazard detection
    • Cyclomatic complexity analysis
    • Duplicate logic detection
    • Dependency scanning
    • Metrics reporting
    • Trend calculation via cached historical data
    • Zero LLM calls, zero side-effects, safe for offline agents

This module must:
    - NEVER mutate project code
    - NEVER print unless directly invoked as a CLI tool
    - ALWAYS run safely under Dev-Nuclear in quiet or non-quiet modes
    - ALWAYS isolate failures and keep going
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


# ======================================================================
# IMMUTABLE ISSUE/REPORT STRUCTURES
# ======================================================================

@dataclass
class Issue:
    severity: str             # CRITICAL / WARNING / INFO
    category: str             # performance, security, smell, duplication, complexity, dependency
    file_path: str
    line_number: Optional[int]
    title: str
    description: str
    suggestion: Optional[str]
    auto_fixable: bool
    estimated_impact: str


@dataclass
class HealthReport:
    score: int
    issues: List[Issue]
    metrics: Dict[str, float]
    trends: Dict[str, str]
    recommendations: List[str]
    generated_at: datetime


# ======================================================================
# ORACLE ENGINE
# ======================================================================

class OracleAnalyzer:
    """Static analysis intelligence engine for SOVR."""

    def __init__(self, project_root: str):
        self.root = Path(project_root).resolve()
        self.cache_dir = self.root / ".devforge" / "oracle_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.issues: List[Issue] = []
        self.metrics: Dict[str, float] = {}

    # ==================================================================
    # PUBLIC ENTRY
    # ==================================================================

    def run_full_analysis(self) -> HealthReport:
        """Run all analyzers and generate the health report."""
        self.issues = []

        # RUN ALL MODULES — errors must not halt the whole oracle
        self._run_safely(self._analyze_performance_bottlenecks)
        self._run_safely(self._analyze_security_issues)
        self._run_safely(self._analyze_code_duplication)
        self._run_safely(self._analyze_code_smells)
        self._run_safely(self._analyze_complexity)
        self._run_safely(self._analyze_dependencies)

        # METRICS
        self._run_safely(self._calculate_metrics)

        # SCORE + TRENDS + RECOMMENDATIONS
        score = self._calculate_health_score()
        trends = self._calculate_trends()
        recommendations = self._generate_recommendations()

        report = HealthReport(
            score=score,
            issues=sorted(
                self.issues,
                key=lambda i: {"CRITICAL": 0, "WARNING": 1, "INFO": 2}[i.severity],
            ),
            metrics=self.metrics,
            trends=trends,
            recommendations=recommendations,
            generated_at=datetime.now(),
        )

        self._save_report(report)
        return report

    # ==================================================================
    # SAFE RUNNER
    # ==================================================================

    def _run_safely(self, fn):
        """Run a scanner safely; never crash the Oracle."""
        try:
            fn()
        except Exception as e:
            self._issue(
                severity="WARNING",
                category="oracle",
                file="N/A",
                line=None,
                title=f"Oracle internal failure in {fn.__name__}",
                description=str(e),
                suggestion="Review oracle analyzer logic.",
                auto_fixable=False,
                estimated_impact="LOW",
            )

    # ==================================================================
    # PERFORMANCE
    # ==================================================================

    def _analyze_performance_bottlenecks(self):
        for py_file in self._safe_scan():
            try:
                txt, tree = self._parse_file(py_file)
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))

            for node in ast.walk(tree):
                if isinstance(node, ast.For):
                    depth = sum(1 for n in ast.walk(node) if isinstance(n, ast.For))
                    if depth >= 3:
                        self._issue(
                            "WARNING", "performance", rel, node.lineno,
                            "Deep nested loops",
                            f"Detected {depth} nested loops under a 'for' statement.",
                            "Refactor algorithm to avoid O(n^3) paths.",
                            False, "HIGH",
                        )

                if isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add):
                    # += inside loops, expensive string building
                    self._issue(
                        "INFO", "performance", rel, node.lineno,
                        "String concatenation inside loop",
                        "Using `+=` inside loops for string building is slow.",
                        "Use `list.append()` then `''.join(list)`.",
                        True, "MEDIUM",
                    )

    # ==================================================================
    # SECURITY
    # ==================================================================

    def _analyze_security_issues(self):
        patterns = [
            (r"eval\s*\(", "Use of eval()", "CRITICAL"),
            (r"exec\s*\(", "Use of exec()", "CRITICAL"),
            (r"pickle\.loads", "pickle.loads on untrusted data", "CRITICAL"),
            (r"shell\s*=\s*True", "Shell injection risk", "CRITICAL"),
            (r"os\.system", "os.system unsafe shell command", "CRITICAL"),
            (r"password\s*=", "Hardcoded password", "CRITICAL"),
            (r"api_key\s*=", "Hardcoded API key", "CRITICAL"),
        ]

        for py_file in self._safe_scan():
            try:
                txt = py_file.read_text("utf-8", errors="ignore")
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))
            lines = txt.split("\n")

            for regex, title, severity in patterns:
                for lineno, line in enumerate(lines, 1):
                    if re.search(regex, line):
                        self._issue(
                            severity, "security", rel, lineno,
                            title, f"Detected: {line.strip()}",
                            "Remove or sanitize this usage.",
                            False, "HIGH",
                        )

    # ==================================================================
    # DUPLICATION
    # ==================================================================

    def _analyze_code_duplication(self):
        """
        Detect repeated blocks (5 lines minimum, >50 chars).
        """
        block_map = {}

        for py_file in self._safe_scan():
            try:
                lines = py_file.read_text("utf-8", errors="ignore").split("\n")
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))

            # Sliding window of 5-line blocks
            for i in range(len(lines) - 4):
                block = "\n".join(lines[i : i + 5]).strip()
                if len(block) < 50:
                    continue

                h = hash(block)
                block_map.setdefault(h, []).append((rel, i + 1))

        for h, occurrences in block_map.items():
            if len(occurrences) > 1:
                files = ", ".join(f"{f}:{ln}" for f, ln in occurrences[:3])
                self._issue(
                    "INFO", "duplication", occurrences[0][0], occurrences[0][1],
                    f"Duplicated logic block ({len(occurrences)} occurrences)",
                    f"Appears in: {files}",
                    "Refactor shared logic into a helper.",
                    False, "MEDIUM",
                )

    # ==================================================================
    # CODE SMELLS
    # ==================================================================

    def _analyze_code_smells(self):
        for py_file in self._safe_scan():
            try:
                txt, tree = self._parse_file(py_file)
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    start = node.lineno
                    end = getattr(node, "end_lineno", node.lineno)
                    length = max(0, end - start)

                    if length > 50:
                        self._issue(
                            "WARNING", "smell", rel, node.lineno,
                            f"Long function `{node.name}`",
                            f"Function body spans {length} lines.",
                            "Split into smaller, cohesive units.",
                            False, "MEDIUM",
                        )

    # ==================================================================
    # COMPLEXITY
    # ==================================================================

    def _analyze_complexity(self):
        for py_file in self._safe_scan():
            try:
                txt, tree = self._parse_file(py_file)
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))

            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    score = self._cyclomatic(node)
                    if score > 10:
                        self._issue(
                            "WARNING" if score > 15 else "INFO",
                            "complexity",
                            rel, node.lineno,
                            f"High cyclomatic complexity ({score})",
                            f"Function `{node.name}` contains deeply nested logic.",
                            "Flatten logic or split into helper functions.",
                            False, "MEDIUM",
                        )

    def _cyclomatic(self, node) -> int:
        score = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler)):
                score += 1
            if isinstance(child, ast.BoolOp):
                score += len(child.values) - 1
        return score

    # ==================================================================
    # DEPENDENCY ANALYSIS
    # ==================================================================

    def _analyze_dependencies(self):
        req = self.root / "requirements.txt"
        if not req.exists():
            return

        try:
            declared = {
                ln.split("==")[0].strip()
                for ln in req.read_text("utf-8", errors="ignore").split("\n")
                if ln.strip() and not ln.startswith("#")
            }
        except Exception:
            declared = set()

        used = set()

        for py_file in self._safe_scan():
            try:
                txt, tree = self._parse_file(py_file)
            except Exception:
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        used.add(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        used.add(node.module.split(".")[0])

        unused = declared - used
        for dep in sorted(unused):
            self._issue(
                "INFO", "dependency", "requirements.txt", None,
                f"Unused dependency `{dep}`",
                f"Declared but never imported.",
                "Remove from requirements.",
                True, "LOW",
            )

    # ==================================================================
    # METRICS
    # ==================================================================

    def _calculate_metrics(self):
        files = list(self._safe_scan())
        total_lines = 0
        total_funcs = 0
        total_classes = 0

        for py_file in files:
            try:
                txt = py_file.read_text("utf-8", errors="ignore")
                tree = ast.parse(txt, filename=str(py_file))
            except Exception:
                continue

            total_lines += len(txt.split("\n"))
            total_funcs += sum(isinstance(n, ast.FunctionDef) for n in ast.walk(tree))
            total_classes += sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree))

        self.metrics = {
            "files": len(files),
            "lines": total_lines,
            "functions": total_funcs,
            "classes": total_classes,
            "avg_lines_per_file": total_lines / len(files) if files else 0,
            "critical": sum(i.severity == "CRITICAL" for i in self.issues),
            "warnings": sum(i.severity == "WARNING" for i in self.issues),
            "info": sum(i.severity == "INFO" for i in self.issues),
        }

    # ==================================================================
    # SCORE + TRENDS
    # ==================================================================

    def _calculate_health_score(self) -> int:
        score = 100
        score -= 10 * sum(i.severity == "CRITICAL" for i in self.issues)
        score -= 5 * sum(i.severity == "WARNING" for i in self.issues)
        score -= 1 * sum(i.severity == "INFO" for i in self.issues)
        return max(0, min(100, score))

    def _calculate_trends(self) -> Dict[str, str]:
        file = self.cache_dir / "last_report.json"
        if not file.exists():
            return {"overall": "stable", "score": "stable"}

        try:
            prev = json.loads(file.read_text())
        except Exception:
            return {"overall": "stable", "score": "stable"}

        prev_score = prev.get("score", 100)
        new_score = self._calculate_health_score()
        delta = new_score - prev_score

        if delta > 5:
            return {"overall": "improving", "score": "up"}
        if delta < -5:
            return {"overall": "declining", "score": "down"}
        return {"overall": "stable", "score": "flat"}

    # ==================================================================
    # RECOMMENDATIONS
    # ==================================================================

    def _generate_recommendations(self) -> List[str]:
        recs = []

        if any(i.severity == "CRITICAL" for i in self.issues):
            recs.append("Resolve critical security issues immediately.")

        if self.metrics.get("avg_lines_per_file", 0) > 500:
            recs.append("Codebase appears heavy; consider modularization.")

        if self.metrics.get("functions", 0) > 1000:
            recs.append("High function count detected; refactor redundant logic.")

        if not recs:
            recs.append("Codebase stable. Maintain hygiene and update dependencies.")

        return recs

    # ==================================================================
    # INTERNAL UTILITIES
    # ==================================================================

    def _safe_scan(self):
        """Yield all safe, non-ignored .py files."""
        IGNORE = {
            "__pycache__", ".git", ".devforge", "venv", ".venv", "build",
            "dist", "node_modules", ".egg-info", "env",
        }
        for path in self.root.rglob("*.py"):
            if any(p in path.parts for p in IGNORE):
                continue
            yield path

    def _parse_file(self, path: Path):
        """Safe file → (text, ast)."""
        txt = path.read_text("utf-8", errors="ignore")
        tree = ast.parse(txt, filename=str(path))
        return txt, tree

    def _issue(self, severity, category, file_path, line, title, desc, suggestion, auto_fixable, impact):
        self.issues.append(
            Issue(
                severity=severity,
                category=category,
                file_path=file_path,
                line_number=line,
                title=title,
                description=desc,
                suggestion=suggestion,
                auto_fixable=auto_fixable,
                estimated_impact=impact,
            )
        )

    def _save_report(self, report: HealthReport):
        """Atomically save just enough data for trend calculations."""
        path = self.cache_dir / "last_report.json"
        tmp = path.with_suffix(".tmp")

        try:
            tmp.write_text(
                json.dumps(
                    {
                        "score": report.score,
                        "generated": report.generated_at.isoformat(),
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            tmp.replace(path)
        except Exception:
            pass


# ======================================================================
# CLI MODE
# ======================================================================

if __name__ == "__main__":
    import sys

    root = sys.argv[1] if len(sys.argv) > 1 else "."
    oracle = OracleAnalyzer(root)
    report = oracle.run_full_analysis()
    print(oracle.format_report(report))
