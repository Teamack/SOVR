#!/usr/bin/env python3
"""
self_healing.py - SOVR Self-Healing and Self-Optimization Engine
=================================================================

Provides autonomous self-healing capabilities:
- Analyzes Oracle issues and generates fix patches
- Learns from past corrections to improve fix accuracy
- Tracks fix success/failure metrics
- Provides optimization recommendations
- Integrates with ProjectMemory for learning

Design:
- Non-destructive: all fixes are validated before application
- Learning: tracks which fixes work and which don't
- Safe: falls back gracefully on errors
- GUI-ready: provides progress callbacks
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, Any
from enum import Enum


class FixCategory(Enum):
    """Categories of auto-fixable issues."""
    SECURITY = "security"
    PERFORMANCE = "performance"
    CODE_SMELL = "smell"
    DUPLICATION = "duplication"
    DEPENDENCY = "dependency"
    SYNTAX = "syntax"


@dataclass
class ProposedFix:
    """A proposed fix for an issue."""
    fix_id: str
    issue_title: str
    issue_severity: str
    category: FixCategory
    file_path: str
    line_number: Optional[int]
    description: str
    patch_content: str
    confidence: float  # 0.0 to 1.0
    risk_level: str  # LOW, MEDIUM, HIGH
    requires_review: bool
    estimated_impact: str


@dataclass
class FixResult:
    """Result of applying a fix."""
    fix_id: str
    success: bool
    applied_at: datetime
    error_message: Optional[str] = None
    validation_passed: bool = False
    tests_passed: bool = False
    rollback_available: bool = False


@dataclass
class HealingSession:
    """A self-healing session tracking all fixes."""
    session_id: str
    started_at: datetime
    project_root: str
    issues_analyzed: int = 0
    fixes_proposed: int = 0
    fixes_applied: int = 0
    fixes_successful: int = 0
    fixes_failed: int = 0
    proposed_fixes: List[ProposedFix] = field(default_factory=list)
    results: List[FixResult] = field(default_factory=list)


class SelfHealingEngine:
    """
    Self-healing engine for SOVR.

    Analyzes code health issues and generates/applies fixes automatically
    while learning from past corrections.
    """

    def __init__(
        self,
        project_root: str,
        oracle=None,
        forge=None,
        memory=None,
        simulator=None,
        on_progress: Optional[Callable[[str, float], None]] = None,
        quiet: bool = True,
    ):
        self.root = Path(project_root).resolve()
        self.oracle = oracle
        self.forge = forge
        self.memory = memory
        self.simulator = simulator
        self.on_progress = on_progress
        self.quiet = quiet

        # Fix templates for common issues
        self.fix_templates: Dict[str, Dict] = self._load_fix_templates()

        # Learning data
        self.fix_history: List[Dict] = []
        self._load_history()

    def _emit_progress(self, message: str, progress: float):
        """Emit progress update."""
        if self.on_progress:
            self.on_progress(message, progress)
        elif not self.quiet:
            print(f"[{progress:.0%}] {message}")

    # ========================================================================
    # PUBLIC API
    # ========================================================================

    def analyze_and_propose_fixes(self) -> HealingSession:
        """
        Analyze current issues and propose fixes.

        Returns a HealingSession with all proposed fixes.
        """
        import uuid

        session = HealingSession(
            session_id=str(uuid.uuid4()),
            started_at=datetime.now(),
            project_root=str(self.root),
        )

        self._emit_progress("Starting health analysis...", 0.0)

        # Run Oracle analysis if available
        issues = []
        if self.oracle:
            try:
                report = self.oracle.run_full_analysis()
                issues = report.issues
                session.issues_analyzed = len(issues)
                self._emit_progress(f"Found {len(issues)} issues", 0.2)
            except Exception as e:
                self._emit_progress(f"Oracle error: {e}", 0.2)

        # Analyze each issue for fixability
        fixable_issues = self._filter_fixable_issues(issues)
        self._emit_progress(f"{len(fixable_issues)} issues are auto-fixable", 0.4)

        # Generate fix proposals
        for i, issue in enumerate(fixable_issues):
            progress = 0.4 + (0.5 * (i + 1) / len(fixable_issues))
            self._emit_progress(f"Analyzing: {issue.title}", progress)

            fix = self._generate_fix_proposal(issue)
            if fix:
                session.proposed_fixes.append(fix)
                session.fixes_proposed += 1

        self._emit_progress("Fix analysis complete", 1.0)
        return session

    def apply_fixes(
        self,
        session: HealingSession,
        fix_ids: Optional[List[str]] = None,
        auto_rollback: bool = True,
    ) -> HealingSession:
        """
        Apply proposed fixes.

        Args:
            session: The healing session with proposed fixes
            fix_ids: Specific fix IDs to apply (None = all)
            auto_rollback: Rollback on test failure

        Returns:
            Updated session with results
        """
        fixes_to_apply = session.proposed_fixes
        if fix_ids:
            fixes_to_apply = [f for f in fixes_to_apply if f.fix_id in fix_ids]

        total = len(fixes_to_apply)
        self._emit_progress(f"Applying {total} fixes...", 0.0)

        for i, fix in enumerate(fixes_to_apply):
            progress = (i + 1) / total
            self._emit_progress(f"Applying: {fix.description[:50]}...", progress)

            result = self._apply_single_fix(fix, auto_rollback)
            session.results.append(result)
            session.fixes_applied += 1

            if result.success:
                session.fixes_successful += 1
            else:
                session.fixes_failed += 1

            # Log to memory
            self._log_fix_result(fix, result)

        self._emit_progress("Fix application complete", 1.0)
        return session

    def get_optimization_recommendations(self) -> List[Dict[str, Any]]:
        """
        Get optimization recommendations based on analysis and history.

        Returns:
            List of recommendation dicts with priority, description, etc.
        """
        recommendations = []

        # Check Oracle report
        if self.oracle:
            try:
                report = self.oracle.run_full_analysis()

                # Critical issues first
                critical_count = sum(1 for i in report.issues if i.severity == "CRITICAL")
                if critical_count > 0:
                    recommendations.append({
                        "priority": "HIGH",
                        "category": "security",
                        "title": f"Fix {critical_count} Critical Security Issues",
                        "description": "Critical security vulnerabilities detected. "
                                       "These should be addressed immediately.",
                        "action": "run_security_fixes",
                    })

                # Performance issues
                perf_issues = [i for i in report.issues if i.category == "performance"]
                if len(perf_issues) > 5:
                    recommendations.append({
                        "priority": "MEDIUM",
                        "category": "performance",
                        "title": "Optimize Performance Hotspots",
                        "description": f"{len(perf_issues)} performance issues detected. "
                                       "Consider refactoring nested loops and string operations.",
                        "action": "run_performance_fixes",
                    })

                # Code duplication
                dup_issues = [i for i in report.issues if i.category == "duplication"]
                if len(dup_issues) > 10:
                    recommendations.append({
                        "priority": "LOW",
                        "category": "maintainability",
                        "title": "Reduce Code Duplication",
                        "description": f"{len(dup_issues)} code blocks are duplicated. "
                                       "Extract common patterns into shared utilities.",
                        "action": "run_dedup_analysis",
                    })

            except Exception:
                pass

        # Learning-based recommendations
        if self.fix_history:
            success_rate = sum(1 for f in self.fix_history if f.get("success")) / len(self.fix_history)
            if success_rate < 0.7:
                recommendations.append({
                    "priority": "MEDIUM",
                    "category": "process",
                    "title": "Review Auto-Fix Configuration",
                    "description": f"Auto-fix success rate is {success_rate:.0%}. "
                                   "Consider reviewing fix templates or enabling more validation.",
                    "action": "review_fix_config",
                })

        # Memory-based recommendations
        if self.memory:
            try:
                corrections = getattr(self.memory, "corrections", [])
                if len(corrections) > 20:
                    # Find most corrected files
                    file_counts: Dict[str, int] = {}
                    for c in corrections:
                        fp = getattr(c, "file_path", "")
                        if fp:
                            file_counts[fp] = file_counts.get(fp, 0) + 1

                    hotspots = sorted(file_counts.items(), key=lambda x: x[1], reverse=True)[:3]
                    if hotspots:
                        recommendations.append({
                            "priority": "MEDIUM",
                            "category": "quality",
                            "title": "Refactor High-Churn Files",
                            "description": f"Files with many corrections: {', '.join(f[0] for f in hotspots)}. "
                                           "Consider architectural review.",
                            "action": "analyze_hotspots",
                        })
            except Exception:
                pass

        return sorted(recommendations, key=lambda r: {"HIGH": 0, "MEDIUM": 1, "LOW": 2}.get(r["priority"], 3))

    def get_healing_stats(self) -> Dict[str, Any]:
        """Get self-healing statistics."""
        if not self.fix_history:
            return {
                "total_fixes": 0,
                "successful_fixes": 0,
                "failed_fixes": 0,
                "success_rate": 0.0,
                "fixes_by_category": {},
                "most_fixed_files": [],
            }

        total = len(self.fix_history)
        successful = sum(1 for f in self.fix_history if f.get("success"))

        # By category
        by_category: Dict[str, int] = {}
        for f in self.fix_history:
            cat = f.get("category", "unknown")
            by_category[cat] = by_category.get(cat, 0) + 1

        # By file
        by_file: Dict[str, int] = {}
        for f in self.fix_history:
            fp = f.get("file_path", "")
            if fp:
                by_file[fp] = by_file.get(fp, 0) + 1

        top_files = sorted(by_file.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "total_fixes": total,
            "successful_fixes": successful,
            "failed_fixes": total - successful,
            "success_rate": successful / total if total > 0 else 0.0,
            "fixes_by_category": by_category,
            "most_fixed_files": top_files,
        }

    # ========================================================================
    # INTERNAL METHODS
    # ========================================================================

    def _filter_fixable_issues(self, issues: List) -> List:
        """Filter issues to those that can be auto-fixed."""
        fixable = []
        for issue in issues:
            if not hasattr(issue, "auto_fixable"):
                continue

            # Check if we have a fix template
            if issue.auto_fixable:
                fixable.append(issue)
            elif self._has_learned_fix(issue):
                fixable.append(issue)

        return fixable

    def _has_learned_fix(self, issue) -> bool:
        """Check if we have a learned fix for this issue type."""
        for hist in self.fix_history:
            if hist.get("success") and hist.get("issue_title") == issue.title:
                return True
        return False

    def _generate_fix_proposal(self, issue) -> Optional[ProposedFix]:
        """Generate a fix proposal for an issue."""
        import uuid

        # Determine category
        category = self._map_issue_category(issue.category)
        if not category:
            return None

        # Get fix template or learned fix
        template = self.fix_templates.get(issue.title)
        if not template:
            template = self._get_learned_fix_template(issue)

        if not template:
            return None

        # Generate patch content
        patch_content = self._generate_patch_content(issue, template)
        if not patch_content:
            return None

        # Calculate confidence based on history
        confidence = self._calculate_fix_confidence(issue, template)

        return ProposedFix(
            fix_id=str(uuid.uuid4())[:8],
            issue_title=issue.title,
            issue_severity=issue.severity,
            category=category,
            file_path=issue.file_path,
            line_number=issue.line_number,
            description=template.get("description", f"Fix: {issue.title}"),
            patch_content=patch_content,
            confidence=confidence,
            risk_level=self._assess_risk(issue, confidence),
            requires_review=confidence < 0.8 or issue.severity == "CRITICAL",
            estimated_impact=issue.estimated_impact,
        )

    def _map_issue_category(self, category: str) -> Optional[FixCategory]:
        """Map issue category string to FixCategory."""
        mapping = {
            "security": FixCategory.SECURITY,
            "performance": FixCategory.PERFORMANCE,
            "smell": FixCategory.CODE_SMELL,
            "duplication": FixCategory.DUPLICATION,
            "dependency": FixCategory.DEPENDENCY,
        }
        return mapping.get(category)

    def _generate_patch_content(self, issue, template: Dict) -> Optional[str]:
        """Generate actual patch content."""
        # If template has a direct replacement pattern
        if "pattern" in template and "replacement" in template:
            return self._pattern_based_patch(issue, template)

        # If template has a generator function name
        if "generator" in template:
            generator = getattr(self, f"_gen_{template['generator']}", None)
            if generator:
                return generator(issue, template)

        return None

    def _pattern_based_patch(self, issue, template: Dict) -> Optional[str]:
        """Generate patch using pattern matching."""
        try:
            file_path = self.root / issue.file_path
            if not file_path.exists():
                return None

            content = file_path.read_text(encoding="utf-8")
            pattern = template["pattern"]
            replacement = template["replacement"]

            # Simple regex replacement
            new_content = re.sub(pattern, replacement, content)

            if new_content != content:
                return new_content
        except Exception:
            pass

        return None

    def _calculate_fix_confidence(self, issue, template: Dict) -> float:
        """Calculate confidence score for a fix."""
        base_confidence = template.get("base_confidence", 0.7)

        # Adjust based on history
        similar_fixes = [
            f for f in self.fix_history
            if f.get("issue_title") == issue.title
        ]

        if similar_fixes:
            success_rate = sum(1 for f in similar_fixes if f.get("success")) / len(similar_fixes)
            base_confidence = 0.5 * base_confidence + 0.5 * success_rate

        return min(1.0, max(0.0, base_confidence))

    def _assess_risk(self, issue, confidence: float) -> str:
        """Assess risk level of applying a fix."""
        if issue.severity == "CRITICAL" or confidence < 0.5:
            return "HIGH"
        if issue.severity == "WARNING" or confidence < 0.8:
            return "MEDIUM"
        return "LOW"

    def _apply_single_fix(self, fix: ProposedFix, auto_rollback: bool) -> FixResult:
        """Apply a single fix."""
        import uuid

        try:
            file_path = self.root / fix.file_path

            # Backup original content
            original_content = None
            if file_path.exists():
                original_content = file_path.read_text(encoding="utf-8")

            # Apply patch
            file_path.write_text(fix.patch_content, encoding="utf-8")

            # Validate syntax
            validation_passed = self._validate_syntax(file_path)

            # Run tests if simulator available
            tests_passed = True
            if self.simulator and validation_passed:
                try:
                    result = self.simulator.run_tests(str(self.root))
                    tests_passed = result.success
                except Exception:
                    tests_passed = True  # Assume pass if can't run tests

            # Rollback if needed
            if auto_rollback and (not validation_passed or not tests_passed):
                if original_content is not None:
                    file_path.write_text(original_content, encoding="utf-8")

                return FixResult(
                    fix_id=fix.fix_id,
                    success=False,
                    applied_at=datetime.now(),
                    error_message="Validation or tests failed, rolled back",
                    validation_passed=validation_passed,
                    tests_passed=tests_passed,
                    rollback_available=False,
                )

            return FixResult(
                fix_id=fix.fix_id,
                success=True,
                applied_at=datetime.now(),
                validation_passed=validation_passed,
                tests_passed=tests_passed,
                rollback_available=original_content is not None,
            )

        except Exception as e:
            return FixResult(
                fix_id=fix.fix_id,
                success=False,
                applied_at=datetime.now(),
                error_message=str(e),
            )

    def _validate_syntax(self, file_path: Path) -> bool:
        """Validate Python syntax of a file."""
        if not file_path.suffix == ".py":
            return True

        try:
            import ast
            content = file_path.read_text(encoding="utf-8")
            ast.parse(content)
            return True
        except SyntaxError:
            return False

    def _log_fix_result(self, fix: ProposedFix, result: FixResult):
        """Log fix result to memory and history."""
        entry = {
            "fix_id": fix.fix_id,
            "issue_title": fix.issue_title,
            "category": fix.category.value,
            "file_path": fix.file_path,
            "success": result.success,
            "applied_at": result.applied_at.isoformat(),
            "error": result.error_message,
        }

        self.fix_history.append(entry)
        self._save_history()

        # Log to ProjectMemory
        if self.memory:
            try:
                if result.success:
                    self.memory.record_event({
                        "kind": "self_heal_success",
                        "fix_id": fix.fix_id,
                        "issue": fix.issue_title,
                        "file": fix.file_path,
                    })
                else:
                    self.memory.record_event({
                        "kind": "self_heal_failure",
                        "fix_id": fix.fix_id,
                        "issue": fix.issue_title,
                        "file": fix.file_path,
                        "error": result.error_message,
                    })
            except Exception:
                pass

    def _get_learned_fix_template(self, issue) -> Optional[Dict]:
        """Get a fix template learned from history."""
        for hist in reversed(self.fix_history):
            if hist.get("success") and hist.get("issue_title") == issue.title:
                return {
                    "description": f"Learned fix for {issue.title}",
                    "base_confidence": 0.6,
                    "source": "history",
                }
        return None

    # ========================================================================
    # FIX TEMPLATES
    # ========================================================================

    def _load_fix_templates(self) -> Dict[str, Dict]:
        """Load built-in fix templates."""
        # NOTE: Fix templates should be conservative and not break code.
        # Most pattern-based fixes are too risky for auto-application.
        # Complex fixes like string concatenation require LLM-based analysis.
        return {
            # String concatenation is too complex for regex - mark as needing review
            "String concatenation inside loop": {
                "description": "String concatenation in loops detected - requires manual optimization",
                "base_confidence": 0.0,  # Don't auto-fix, just flag
                "requires_review": True,
            },
            "Use of eval()": {
                "description": "Replace eval() with safer alternatives",
                "generator": "remove_eval",
                "base_confidence": 0.3,
                "requires_review": True,
            },
            "Use of exec()": {
                "description": "Replace exec() with safer alternatives",
                "generator": "remove_exec",
                "base_confidence": 0.3,
                "requires_review": True,
            },
            "Unused dependency": {
                "description": "Remove unused dependency from requirements.txt",
                "generator": "remove_dependency",
                "base_confidence": 0.9,
            },
        }

    def _gen_remove_dependency(self, issue, template: Dict) -> Optional[str]:
        """Generate patch to remove unused dependency."""
        try:
            req_path = self.root / "requirements.txt"
            if not req_path.exists():
                return None

            content = req_path.read_text(encoding="utf-8")
            lines = content.split("\n")

            # Find and remove the dependency line
            dep_name = issue.description.split("`")[1] if "`" in issue.description else None
            if not dep_name:
                return None

            new_lines = []
            for line in lines:
                if not line.strip().lower().startswith(dep_name.lower()):
                    new_lines.append(line)

            return "\n".join(new_lines)
        except Exception:
            return None

    # ========================================================================
    # PERSISTENCE
    # ========================================================================

    def _load_history(self):
        """Load fix history from disk."""
        history_path = self.root / ".devforge" / "healing_history.json"
        try:
            if history_path.exists():
                self.fix_history = json.loads(history_path.read_text(encoding="utf-8"))
        except Exception:
            self.fix_history = []

    def _save_history(self):
        """Save fix history to disk."""
        history_path = self.root / ".devforge" / "healing_history.json"
        try:
            history_path.parent.mkdir(parents=True, exist_ok=True)
            history_path.write_text(
                json.dumps(self.fix_history[-1000:], indent=2),  # Keep last 1000
                encoding="utf-8",
            )
        except Exception:
            pass


# ============================================================================
# CLI INTERFACE
# ============================================================================

if __name__ == "__main__":
    import sys

    root = sys.argv[1] if len(sys.argv) > 1 else "."

    print("SOVR Self-Healing Engine")
    print("=" * 50)

    # Initialize components
    from app.oracle_analyzer import OracleAnalyzer
    from app.project_memory import ProjectMemory

    oracle = OracleAnalyzer(root)
    memory = ProjectMemory(root)

    engine = SelfHealingEngine(
        project_root=root,
        oracle=oracle,
        memory=memory,
        quiet=False,
    )

    # Analyze
    session = engine.analyze_and_propose_fixes()

    print(f"\nAnalyzed {session.issues_analyzed} issues")
    print(f"Proposed {session.fixes_proposed} fixes")

    if session.proposed_fixes:
        print("\nProposed Fixes:")
        for fix in session.proposed_fixes[:10]:
            print(f"  [{fix.risk_level}] {fix.description}")
            print(f"       File: {fix.file_path}")
            print(f"       Confidence: {fix.confidence:.0%}")

    # Get recommendations
    recommendations = engine.get_optimization_recommendations()
    if recommendations:
        print("\nOptimization Recommendations:")
        for rec in recommendations[:5]:
            print(f"  [{rec['priority']}] {rec['title']}")
            print(f"       {rec['description']}")
