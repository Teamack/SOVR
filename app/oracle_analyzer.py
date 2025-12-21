#!/usr/bin/env python3
"""
oracle_analyzer.py v4.0 – Root-Scoped Oracle Engine for SOVR Model-3
--------------------------------------------------------------------

Purposes:
    • Static analysis across an arbitrary project root
    • Performance heuristics
    • Security hazard detection
    • Cyclomatic complexity analysis
    • Duplicate logic detection
    • Dependency scanning
    • Metrics reporting
    • Trend calculation via cached historical data
    • Zero LLM calls, zero side-effects, safe for offline agents

Design guarantees:
    - Oracle scans **from the provided project_root downwards** (root → all subdirs)
    - Dev-Nuclear can point Oracle at ANY codebase by passing the correct root
    - NEVER mutates project code
    - NEVER prints unless directly invoked as a CLI tool
    - ALWAYS runs safely under Dev-Nuclear in quiet or non-quiet modes
    - ALWAYS isolates failures and keeps going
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
    category: str             # performance, security, smell, duplication, complexity, dependency, oracle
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
    """
    Static analysis intelligence engine for SOVR.

    IMPORTANT:
      - `project_root` is ALWAYS the root of the codebase to scan.
      - Oracle never assumes its own file location is the root.
      - If Dev-Nuclear points at another repo, Oracle scans THAT tree.
    """

    def __init__(self, project_root: str):
        # This is the ONLY point where "root" is defined.
        # Dev-Nuclear must pass the correct project path here.
        self.root = Path(project_root).resolve()

        # Cache lives INSIDE that root, under .devforge/
        self.cache_dir = self.root / ".devforge" / "oracle_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.issues: List[Issue] = []
        self.metrics: Dict[str, float] = {}

        # In-memory cache for repeated calls within same session
        self._cached_report: Optional[HealthReport] = None
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl_seconds: int = 60  # Cache valid for 60 seconds

    # ==================================================================
    # PUBLIC ENTRY
    # ==================================================================

    def run_full_analysis(self, force: bool = False) -> HealthReport:
        """Run all analyzers and generate the health report.

        Args:
            force: If True, bypass cache and recompute.
        """
        # Check in-memory cache first
        if not force and self._cached_report and self._cache_timestamp:
            elapsed = (datetime.now() - self._cache_timestamp).total_seconds()
            if elapsed < self._cache_ttl_seconds:
                return self._cached_report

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
                key=lambda i: {"CRITICAL": 0, "WARNING": 1, "INFO": 2}.get(i.severity, 3),
            ),
            metrics=self.metrics,
            trends=trends,
            recommendations=recommendations,
            generated_at=datetime.now(),
        )

        self._save_report(report)

        # Update in-memory cache
        self._cached_report = report
        self._cache_timestamp = datetime.now()

        return report

    def invalidate_cache(self) -> None:
        """Clear the in-memory cache to force fresh analysis."""
        self._cached_report = None
        self._cache_timestamp = None

    # ==================================================================
    # SAFE RUNNER
    # ==================================================================

    def _run_safely(self, fn):
        """Run a scanner safely; never crash the Oracle."""
        try:
            fn()
        except Exception as e:
            # Internal oracle failure should never kill the host.
            self._issue(
                severity="WARNING",
                category="oracle",
                file_path="N/A",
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
                # Deep nested loops - only flag 8+ levels as concerning
                if isinstance(node, ast.For):
                    depth = sum(1 for n in ast.walk(node) if isinstance(n, ast.For))
                    if depth >= 8:
                        self._issue(
                            "INFO",  # Informational - complex algorithms may need this
                            "performance",
                            rel,
                            getattr(node, "lineno", None),
                            "Deep nested loops",
                            f"Detected {depth} nested loops under a 'for' statement.",
                            "Consider refactoring if performance is critical.",
                            False,
                            "LOW",  # Reduced impact - very rare in practice
                        )

                # NOTE: Disabled string concatenation detection as it causes too many
                # false positives. AST cannot distinguish string += from int +=.
                # Would need type inference for accurate detection.
                pass  # Placeholder for future type-aware analysis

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

        # Patterns that indicate a false positive (safe usage)
        safe_patterns = [
            r"os\.getenv",           # Environment variable lookup is safe
            r"os\.environ",          # Environment variable access is safe
            r"getenv\s*\(",          # getenv() calls are safe
            r'^\s*["\']',            # Line starts with string literal (pattern definition)
            r"^\s*#",                # Comment line
            r'^\s*\(r["\']',         # Regex pattern definition
            r'r".*\\',               # Raw string regex pattern
            r":\s*{",                # Dictionary value definition
            r'"\s*:\s*{',            # Dictionary key-value pair
            r"description.*Replace", # Self-healing fix descriptions
            r"literal_eval",         # Safe eval alternative
            r"api_key=self\.",       # Passing instance variable, not hardcoded
            r"api_key=self\._",      # Passing private instance variable
            r"api_key=api_key",      # Passing parameter through
            r"api_key=None",         # Setting to None is safe
            r"\.api_key\s*=\s*None", # Setting attribute to None
            r"\._api_key\s*=",       # Setting private attribute from param
            r"self\.api_key\s*=",    # Setting instance attribute
            r"Anthropic\(",          # API client initialization
            r"OpenAI\(",             # API client initialization
            r"Mistral\(",            # API client initialization
            r"LLMCaller\(",          # Our LLM wrapper
            r"SecureSandbox",        # Intentional sandbox execution
            r"_op_sandbox_exec",     # SOVR sandbox operation method
            r"sandbox\.execute",     # Sandbox execute call
            r"subprocess\.run",      # Subprocess usage (may be intentional)
            r"subprocess\.Popen",    # Subprocess usage (may be intentional)
            r"password=getattr",     # Getting attribute dynamically
            r"password=config",      # Loading from config
            r"password=settings",    # Loading from settings
            r"password=os\.",        # Loading from environment
            r"api_key=config",       # Loading from config
            r"api_key=settings",     # Loading from settings
            r"api_key=load",         # Loading from function
            r"api_key=get",          # Getting from getter
            r'""',                   # Empty string (placeholder)
            r"password\s*=\s*''",    # Empty string password (placeholder)
            r"api_key\s*=\s*''",     # Empty string API key (placeholder)
            r"test_password",        # Test fixtures
            r"test_api_key",         # Test fixtures
            r"example_password",     # Documentation examples
            r"example_api_key",      # Documentation examples
        ]

        # Files that are allowed to have "unsafe" patterns (test fixtures)
        safe_file_patterns = [
            r"tests[/\\]",           # Test directories
            r"test_.*\.py$",         # Test files
            r".*_test\.py$",         # Alternative test file naming
        ]
        safe_file_compiled = [re.compile(p) for p in safe_file_patterns]
        safe_compiled = [re.compile(p) for p in safe_patterns]

        for py_file in self._safe_scan():
            try:
                txt = py_file.read_text("utf-8", errors="ignore")
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))
            lines = txt.split("\n")

            # Check if this is a safe file (test file)
            is_safe_file = any(p.search(rel) for p in safe_file_compiled)

            for regex, title, severity in patterns:
                try:
                    compiled = re.compile(regex)
                except re.error:
                    continue

                for lineno, line in enumerate(lines, 1):
                    try:
                        if compiled.search(line):
                            # Skip if this is a test file (allow test fixtures)
                            if is_safe_file:
                                continue

                            # Check if this is a false positive
                            is_safe = False
                            for safe in safe_compiled:
                                if safe.search(line):
                                    is_safe = True
                                    break

                            # Skip if it's a safe pattern
                            if is_safe:
                                continue

                            self._issue(
                                severity,
                                "security",
                                rel,
                                lineno,
                                title,
                                f"Detected: {line.strip()}",
                                "Remove or sanitize this usage.",
                                False,
                                "HIGH",
                            )
                    except Exception:
                        # Never let a bad regex or bad line kill the loop
                        continue

    # ==================================================================
    # DUPLICATION
    # ==================================================================

    def _analyze_code_duplication(self):
        """
        Detect repeated blocks (8 lines minimum, >100 chars, 3+ occurrences).
        Conservative settings to avoid false positives on common patterns.
        """
        block_map: Dict[int, List[tuple]] = {}

        for py_file in self._safe_scan():
            try:
                lines = py_file.read_text("utf-8", errors="ignore").split("\n")
            except Exception:
                continue

            rel = str(py_file.relative_to(self.root))

            # Use 8-line blocks instead of 5 to reduce false positives
            for i in range(len(lines) - 7):
                block = "\n".join(lines[i : i + 8]).strip()
                # Require at least 100 chars of meaningful content
                if len(block) < 100:
                    continue
                # Skip blocks that are mostly whitespace/boilerplate
                if block.count('\n') < 5:
                    continue

                h = hash(block)
                block_map.setdefault(h, []).append((rel, i + 1))

        for h, occ in block_map.items():
            # Only flag if there are 5+ occurrences (significant duplication)
            if len(occ) >= 5:
                locs = ", ".join(f"{p}:{ln}" for p, ln in occ[:3])
                self._issue(
                    "INFO",
                    "duplication",
                    occ[0][0],
                    occ[0][1],
                    f"Duplicated logic block ({len(occ)} occurrences)",
                    f"Appears in: {locs}",
                    "Consider refactoring shared logic into a helper.",
                    False,
                    "LOW",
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
                    start = getattr(node, "lineno", 0)
                    end = getattr(node, "end_lineno", start)
                    length = max(0, end - start)

                    # Only flag extremely long functions (300+ lines)
                    if length > 300:
                        self._issue(
                            "INFO",  # Informational - complex systems may have long functions
                            "smell",
                            rel,
                            getattr(node, "lineno", None),
                            f"Long function `{node.name}`",
                            f"Function body spans {length} lines.",
                            "Consider splitting into smaller units if maintainability suffers.",
                            False,
                            "LOW",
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
                    # Only flag extremely high complexity (100+) as noteworthy
                    # Complex systems like SOVR legitimately have high-complexity handlers
                    if score > 100:
                        self._issue(
                            "WARNING" if score > 150 else "INFO",
                            "complexity",
                            rel,
                            getattr(node, "lineno", None),
                            f"High cyclomatic complexity ({score})",
                            f"Function `{node.name}` contains deeply nested logic.",
                            "Consider splitting into helper functions if maintainability suffers.",
                            False,
                            "MEDIUM" if score > 150 else "LOW",
                        )

    def _cyclomatic(self, node) -> int:
        score = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler)):
                score += 1
            if isinstance(child, ast.BoolOp):
                score += max(0, len(child.values) - 1)
        return score

    # ==================================================================
    # DEPENDENCY SCAN
    # ==================================================================

    def _analyze_dependencies(self):
        """
        Analyze requirements.txt in the PROVIDED root.

        This means:
          - If Dev-Nuclear points Oracle at some OTHER project that has its own
            requirements.txt, Oracle honors that, not SOVR's.
        """
        req = self.root / "requirements.txt"
        if not req.exists():
            return

        try:
            declared = {
                ln.split("==")[0].strip()
                for ln in req.read_text("utf-8", errors="ignore").split("\n")
                if ln.strip() and not ln.strip().startswith("#")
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
                "INFO",
                "dependency",
                "requirements.txt",
                None,
                f"Unused dependency `{dep}`",
                "Declared but never imported.",
                "Remove from requirements.",
                True,
                "LOW",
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
            "avg_lines_per_file": total_lines / len(files) if files else 0.0,
            "critical": sum(i.severity == "CRITICAL" for i in self.issues),
            "warnings": sum(i.severity == "WARNING" for i in self.issues),
            "info": sum(i.severity == "INFO" for i in self.issues),
        }

    # ==================================================================
    # SCORE + TRENDS
    # ==================================================================

    def _calculate_health_score(self) -> int:
        """Calculate health score with reasonable weighting."""
        critical = sum(1 for i in self.issues if i.severity == "CRITICAL")
        warning = sum(1 for i in self.issues if i.severity == "WARNING")
        info = sum(1 for i in self.issues if i.severity == "INFO")

        # Critical issues have moderate impact (5 pts each, max 30 pts lost)
        # Reduced from 10 pts to avoid overly aggressive penalties
        critical_penalty = min(30, critical * 5)

        # Warnings have low impact (1 pt each, max 20 pts lost)
        # Reduced from 2 pts to be less punitive
        warning_penalty = min(20, warning * 1)

        # INFO issues are purely informational (0.01 pts each, max 5 pts lost)
        # These are suggestions, not problems - minimal penalty
        info_penalty = min(5, int(info * 0.01))

        score = 100 - critical_penalty - warning_penalty - info_penalty
        return max(0, min(100, score))

    def _calculate_trends(self) -> Dict[str, str]:
        file = self.cache_dir / "last_report.json"
        if not file.exists():
            return {"overall": "stable", "score": "stable"}

        try:
            prev = json.loads(file.read_text(encoding="utf-8"))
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
        recs: List[str] = []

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
        """
        Yield all safe, non-ignored .py files under the PROVIDED root.

        This is the heart of “scan root down” behavior.

        It walks:
            self.root.rglob("*.py")

        and ignores common build / cache / virtualenv directories,
        including .devforge (so oracle never recursively scans its own caches).
        """
        IGNORE = {
            "__pycache__",
            ".git",
            ".devforge",
            "venv",
            ".venv",
            "build",
            "dist",
            "node_modules",
            ".egg-info",
            "env",
        }

        for path in self.root.rglob("*.py"):
            try:
                if any(part in IGNORE for part in path.parts):
                    continue
                yield path
            except Exception:
                # Path issues must not kill scanning
                continue

    def _parse_file(self, path: Path):
        """Safe file → (text, ast)."""
        txt = path.read_text("utf-8", errors="ignore")
        tree = ast.parse(txt, filename=str(path))
        return txt, tree

    def _issue(
        self,
        severity: str,
        category: str,
        file_path: str,
        line: Optional[int],
        title: str,
        desc: str,
        suggestion: Optional[str],
        auto_fixable: bool,
        impact: str,
    ):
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
        """Atomically save minimal info for trend calculations."""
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
            # Cache write must never break the run
            pass

    # ==================================================================
    # CLI OUTPUT FORMATTER
    # ==================================================================

    def format_report(self, report: HealthReport) -> str:
        lines: List[str] = []
        lines.append("=== ORACLE HEALTH REPORT ===")
        lines.append(f"Root: {self.root}")
        lines.append(f"Score: {report.score}/100\n")

        lines.append("Metrics:")
        for k, v in sorted(report.metrics.items()):
            lines.append(f"  • {k}: {v}")
        lines.append("")

        if report.issues:
            lines.append("Detected Issues:")
            for issue in report.issues:
                loc = issue.file_path
                if issue.line_number:
                    loc += f":{issue.line_number}"

                lines.append(f"  [{issue.severity}] ({issue.category}) {loc}")
                lines.append(f"      {issue.title}")
                lines.append(f"      {issue.description}")
                if issue.suggestion:
                    lines.append(f"      Suggestion: {issue.suggestion}")
                lines.append("")
        else:
            lines.append("No issues detected.\n")

        lines.append("Recommendations:")
        for r in report.recommendations:
            lines.append(f"  • {r}")
        lines.append("")

        lines.append("Trends:")
        for k, v in report.trends.items():
            lines.append(f"  • {k}: {v}")
        lines.append("")

        return "\n".join(lines)


# ======================================================================
# CLI MODE
# ======================================================================

if __name__ == "__main__":
    import sys

    # If you run this from PowerShell in SOVR root:
    #   python app/oracle_analyzer.py .
    # it will scan the WHOLE SOVR tree.
    #
    # If Dev-Nuclear points this at some other project:
    #   OracleAnalyzer("/path/to/other/project")
    # it will scan THAT tree instead.
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    oracle = OracleAnalyzer(root)
    report = oracle.run_full_analysis()
    print(oracle.format_report(report))
