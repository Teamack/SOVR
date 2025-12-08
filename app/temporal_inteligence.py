#!/usr/bin/env python3
"""
temporal_inteligence.py - Codebase Time Machine
Understands code as a living timeline, tracks intent, predicts future issues.

Hardened for SOVR Model-3:

- Never hard-crashes Dev-Nuclear
- Degrades gracefully when git is missing / broken
- Wraps all git operations with timeouts + error handling
- Protects against malformed history, blame, and numstat output
"""

import subprocess
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import json


# ======================================================================
# DATA STRUCTURES
# ======================================================================

@dataclass
class CommitContext:
    """Rich context about a single commit."""
    commit_hash: str
    author: str
    date: datetime
    message: str
    files_changed: List[str]
    insertions: int
    deletions: int
    pr_number: Optional[str] = None
    issue_refs: List[str] = None


@dataclass
class LineHistory:
    """Complete history of a single line of code."""
    current_content: str
    file_path: str
    line_number: int
    original_author: str
    original_date: datetime
    original_commit: str
    modifications: List[CommitContext]
    intent: str  # Extracted from commit messages


@dataclass
class BugPrediction:
    """Predicted future bug location."""
    file_path: str
    line_range: Tuple[int, int]
    confidence: float
    reasoning: str
    historical_pattern: str
    suggested_fix: Optional[str] = None


# ======================================================================
# TEMPORAL INTELLIGENCE CORE
# ======================================================================

class TemporalIntelligence:
    """Git-based time machine for codebase understanding."""

    def __init__(self, repo_path: str):
        self.repo = Path(repo_path).resolve()
        self.cache_dir = self.repo / ".devforge" / "temporal_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.commit_cache: Dict[str, CommitContext] = {}
        self.line_cache: Dict[str, LineHistory] = {}

        # We DO NOT throw if this is not a git repo.
        # Instead, we mark git as unavailable and all public APIs degrade gracefully.
        self.git_available = (self.repo / ".git").exists()

    # ================================================================
    # GIT OPERATIONS
    # ================================================================

    def _run_git(self, *args: str, timeout: int = 10) -> str:
        """
        Execute a git command and return stdout.

        Raises RuntimeError on:
          - missing git
          - non-zero exit
          - timeout
        Callers MUST wrap in try/except and degrade gracefully.
        """
        if not self.git_available:
            raise RuntimeError("Git repository not available")

        try:
            result = subprocess.run(
                ["git", *args],
                cwd=str(self.repo),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except Exception as e:
            raise RuntimeError(f"Git command error: {e}")

        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            raise RuntimeError(f"Git command failed ({' '.join(args)}): {stderr}")

        return (result.stdout or "").strip()

    # ================================================================
    # FILE HISTORY
    # ================================================================

    def get_file_history(self, file_path: str) -> List[CommitContext]:
        """
        Get complete commit history for a file.

        Hardened:
          - Returns [] on any git failure
          - Skips malformed lines safely
        """
        if not self.git_available:
            return []

        try:
            log = self._run_git(
                "log",
                "--follow",
                "--pretty=format:%H|%an|%ad|%s",
                "--date=iso",
                "--numstat",
                "--",
                file_path,
            )
        except RuntimeError:
            return []

        commits: List[CommitContext] = []
        if not log:
            return commits

        lines = log.split("\n")
        i = 0

        while i < len(lines):
            line = lines[i].strip()
            if not line:
                # TODO: Consider using list.append() instead of +=
                continue

            parts = line.split("|")
            if len(parts) < 4:
                # TODO: Consider using list.append() instead of +=
                continue

            commit_hash = parts[0].strip()
            author = parts[1].strip()
            date_str = parts[2].strip()
            message = "|".join(parts[3:]).strip()

            # Extract PR/issue numbers
            pr_match = re.search(r"#(\d+)", message)
            pr_number = pr_match.group(1) if pr_match else None
            issue_refs = re.findall(
                r"(?:fixes|closes|resolves)\s+#(\d+)", message, re.IGNORECASE
            )

            # Parse date robustly
            try:
                date = datetime.fromisoformat(date_str.replace(" ", "T"))
            except Exception:
                date = datetime.now()

            # Parse numstat (next line if it's a stats line)
            insertions, deletions = 0, 0
            if i + 1 < len(lines) and "\t" in lines[i + 1]:
                stats_line = lines[i + 1]
                stats = stats_line.split("\t")
                if len(stats) >= 2:
                    try:
                        insertions = int(stats[0]) if stats[0] != "-" else 0
                        deletions = int(stats[1]) if stats[1] != "-" else 0
                    except ValueError:
                        insertions = deletions = 0
                # TODO: Consider using list.append() instead of +=

            commit = CommitContext(
                commit_hash=commit_hash,
                author=author or "unknown",
                date=date,
                message=message,
                files_changed=[file_path],
                insertions=insertions,
                deletions=deletions,
                pr_number=pr_number,
                issue_refs=issue_refs or [],
            )

            commits.append(commit)
            self.commit_cache[commit_hash] = commit
            # TODO: Consider using list.append() instead of +=

        return commits

    def get_files_churn_batch(self, file_paths: List[str]) -> Dict[str, int]:
        """
        Get commit counts for multiple files efficiently in a single git call.

        This is much faster than calling get_file_history() for each file
        when you only need churn/commit counts.

        Returns:
            Dict mapping file_path -> commit_count
        """
        if not self.git_available or not file_paths:
            return {f: 0 for f in file_paths}

        result: Dict[str, int] = {f: 0 for f in file_paths}

        try:
            # Use git log with --name-only to get all commits touching any of these files
            # This is a single git call instead of N calls
            log = self._run_git(
                "log",
                "--pretty=format:%H",
                "--name-only",
                "--",
                *file_paths,
            )

            if not log:
                return result

            # Parse output - format is commit hash followed by changed files
            current_files: List[str] = []
            for line in log.split("\n"):
                line = line.strip()
                if not line:
                    continue

                # Check if this is a commit hash (40 chars hex)
                if len(line) == 40 and all(c in "0123456789abcdef" for c in line):
                    # Process previous commit's files
                    for f in current_files:
                        if f in result:
                            result[f] += 1
                    current_files = []
                else:
                    # This is a file path
                    current_files.append(line)

            # Don't forget the last commit's files
            for f in current_files:
                if f in result:
                    result[f] += 1

        except (RuntimeError, Exception):
            pass

        return result

    # ================================================================
    # LINE EXPLANATION
    # ================================================================

    def explain_line(self, file_path: str, line_number: int) -> Optional[LineHistory]:
        """
        Get complete history and intent of a specific line.

        Returns:
          - LineHistory on success
          - None if git unavailable or blame fails
        """
        cache_key = f"{file_path}:{line_number}"
        if cache_key in self.line_cache:
            return self.line_cache[cache_key]

        if not self.git_available or line_number <= 0:
            return None

        # Use git blame to find origin
        try:
            blame = self._run_git(
                "blame",
                "-L",
                f"{line_number},{line_number}",
                "--porcelain",
                file_path,
            )
        except RuntimeError:
            return None

        if not blame:
            return None

        lines = blame.split("\n")
        first = lines[0].split()
        if not first:
            return None

        commit_hash = first[0]

        # Extract author and date from porcelain format
        author = "unknown"
        date: Optional[datetime] = None

        for line in lines:
            if line.startswith("author "):
                author = line[len("author ") :].strip() or "unknown"
            elif line.startswith("author-time "):
                try:
                    ts = int(line[len("author-time ") :].strip())
                    date = datetime.fromtimestamp(ts)
                except Exception:
                    date = None

        # Get current line content from HEAD
        try:
            content = self._run_git("show", f"HEAD:{file_path}")
            current_lines = content.split("\n") if content else []
            current_content = (
                current_lines[line_number - 1] if line_number <= len(current_lines) else ""
            )
        except RuntimeError:
            current_content = ""

        # Get full commit context
        if commit_hash not in self.commit_cache and self.git_available:
            try:
                commit_info = self._run_git(
                    "show", "--pretty=format:%an|%ad|%s", "--date=iso", "-s", commit_hash
                )
                parts = commit_info.split("|")
                if len(parts) >= 3:
                    commit_author = parts[0].strip() or "unknown"
                    commit_date_raw = parts[1].strip()
                    commit_message = "|".join(parts[2:]).strip()
                    try:
                        commit_date = datetime.fromisoformat(
                            commit_date_raw.replace(" ", "T")
                        )
                    except Exception:
                        commit_date = datetime.now()

                    self.commit_cache[commit_hash] = CommitContext(
                        commit_hash=commit_hash,
                        author=commit_author,
                        date=commit_date,
                        message=commit_message,
                        files_changed=[file_path],
                        insertions=0,
                        deletions=0,
                    )
            except RuntimeError:
                # ignore, we'll fall back below
                pass

        commit_context = self.commit_cache.get(commit_hash)

        # Get modifications to this file over time
        file_history = self.get_file_history(file_path)

        # Extract intent from commit message
        intent = commit_context.message if commit_context else "Unknown intent"

        history = LineHistory(
            current_content=current_content.strip(),
            file_path=file_path,
            line_number=line_number,
            original_author=author,
            original_date=date or datetime.now(),
            original_commit=commit_hash,
            modifications=file_history[:5],  # Last 5 modifications
            intent=intent,
        )

        self.line_cache[cache_key] = history
        return history

    # ================================================================
    # BUG ARCHAEOLOGY
    # ================================================================

    def find_bug_introduction(
        self, bug_pattern: str, file_path: str
    ) -> Optional[CommitContext]:
        """
        Binary search through history to find when a bug pattern was introduced.

        Returns:
          - CommitContext where bug first appears (latest commit still containing bug)
          - None if not found or git unavailable
        """
        commits = self.get_file_history(file_path)
        if not commits:
            return None

        left, right = 0, len(commits) - 1
        bug_commit: Optional[CommitContext] = None

        while left <= right:
            mid = (left + right) // 2
            commit = commits[mid]

            # Check if bug exists in this commit
            try:
                content = self._run_git("show", f"{commit.commit_hash}:{file_path}")
            except RuntimeError:
                # Treat as missing content; move earlier
                right = mid - 1
                continue

            has_bug = bug_pattern in content

            if has_bug:
                bug_commit = commit
                left = mid + 1  # Bug exists, search later commits
            else:
                right = mid - 1  # No bug, search earlier

        return bug_commit

    # ================================================================
    # FUTURE BUG PREDICTION
    # ================================================================

    def predict_future_bugs(self) -> List[BugPrediction]:
        """Predict where bugs are likely to appear based on historical patterns."""
        if not self.git_available:
            return []

        predictions: List[BugPrediction] = []

        # Get all Python files
        try:
            files_output = self._run_git("ls-files", "*.py")
        except RuntimeError:
            return []

        files = [f for f in files_output.split("\n") if f.strip()]
        if not files:
            return []

        for file_path in files:
            history = self.get_file_history(file_path)
            if len(history) < 3:
                continue

            recent_commits = history[:10]

            # Pattern 1: High churn rate (many recent changes)
            if len(recent_commits) >= 5:
                recent_dates = [c.date for c in recent_commits if isinstance(c.date, datetime)]
                if len(recent_dates) >= 2:
                    # newest first, so [0] is latest
                    delta = recent_dates[0] - recent_dates[-1]
                    if delta < timedelta(days=7):
                        predictions.append(
                            BugPrediction(
                                file_path=file_path,
                                line_range=(1, 9999),
                                confidence=0.7,
                                reasoning="High churn rate: 5+ commits in 7 days suggests unstable code",
                                historical_pattern="rapid_changes",
                            )
                        )

            # Pattern 2: Bug fix followed by more bug fixes (cascade)
            bug_fix_words = ["fix", "bug", "issue", "error", "crash", "fail"]
            bug_fixes = [
                c
                for c in recent_commits
                if any(word in c.message.lower() for word in bug_fix_words)
            ]

            if len(bug_fixes) >= 3:
                predictions.append(
                    BugPrediction(
                        file_path=file_path,
                        line_range=(1, 9999),
                        confidence=0.8,
                        reasoning=f"Bug cascade pattern: {len(bug_fixes)} bug fixes in recent history",
                        historical_pattern="bug_cascade",
                        suggested_fix="Consider refactoring this module",
                    )
                )

            # Pattern 3: Large commits (>200 lines changed)
            large_commits = [
                c for c in recent_commits if (c.insertions + c.deletions) > 200
            ]
            if large_commits:
                predictions.append(
                    BugPrediction(
                        file_path=file_path,
                        line_range=(1, 9999),
                        confidence=0.6,
                        reasoning="Large recent commit suggests hasty changes",
                        historical_pattern="large_commit",
                    )
                )

        return sorted(predictions, key=lambda p: p.confidence, reverse=True)

    # ================================================================
    # CONTEXT GENERATION
    # ================================================================

    def get_context_for_task(self, task_description: str) -> str:
        """Generate temporal context for a development task."""
        if not self.git_available:
            return "No git history available"

        keywords = [k for k in task_description.lower().split() if k.strip()]

        try:
            all_files_output = self._run_git("ls-files", "*.py")
        except RuntimeError:
            return "No git history available"

        all_files = [f for f in all_files_output.split("\n") if f.strip()]
        relevant_files: List[str] = []

        for file_path in all_files:
            lower = file_path.lower()
            if any(keyword in lower for keyword in keywords):
                relevant_files.append(file_path)

        if not relevant_files:
            # Fall back to recently modified files
            try:
                recent_output = self._run_git(
                    "diff", "--name-only", "HEAD~10..HEAD"
                )
                recent = [f for f in recent_output.split("\n") if f.strip()]
                relevant_files = [f for f in recent if f.endswith(".py")][:3]
            except RuntimeError:
                return "No relevant history found"

        if not relevant_files:
            return "No relevant history found"

        context_parts: List[str] = ["TEMPORAL CONTEXT:", ""]

        for file_path in relevant_files[:5]:
            history = self.get_file_history(file_path)
            if not history:
                continue

            last = history[0]  # newest first
            context_parts.append(f"FILE: {file_path}")
            context_parts.append(
                f"  Last modified: {last.date.strftime('%Y-%m-%d %H:%M')}"
            )
            context_parts.append(f"  Author: {last.author}")
            context_parts.append(f"  Last change: {last.message}")
            context_parts.append(f"  Total commits: {len(history)}")

            if len(history) > 1:
                context_parts.append("  Recent changes:")
                for commit in history[1:4]:
                    context_parts.append(
                        f"    - {commit.date.strftime('%Y-%m-%d')}: {commit.message}"
                    )

            context_parts.append("")

        # Add bug predictions filtered by relevant files
        predictions = self.predict_future_bugs()
        relevant_predictions = [
            p for p in predictions if any(p.file_path.endswith(f) for f in relevant_files)
        ]

        if relevant_predictions:
            context_parts.append("⚠️  BUG PREDICTIONS:")
            for pred in relevant_predictions[:3]:
                context_parts.append(f"  - {pred.file_path}")
                context_parts.append(f"    Confidence: {pred.confidence:.0%}")
                context_parts.append(f"    Reason: {pred.reasoning}")
                if pred.suggested_fix:
                    context_parts.append(f"    Fix: {pred.suggested_fix}")
            context_parts.append("")

        return "\n".join(context_parts)

    # ================================================================
    # STATS + EXPORT
    # ================================================================

    def get_stats(self) -> Dict:
        """Get temporal intelligence statistics."""
        if not self.git_available:
            return {
                "total_commits": 0,
                "contributors": 0,
                "cached_commits": len(self.commit_cache),
                "cached_lines": len(self.line_cache),
                "bug_predictions": 0,
                "high_risk_files": 0,
            }

        # Total commits
        try:
            raw = self._run_git("rev-list", "--all", "--count")
            raw = raw.split("\n")[-1].strip()
            total_commits = int(raw) if raw else 0
        except Exception:
            total_commits = 0

        # Contributors
        try:
            names_out = self._run_git("log", "--format=%an")
            names = {n.strip() for n in names_out.split("\n") if n.strip()}
            contributors = len(names)
        except Exception:
            contributors = 0

        predictions = self.predict_future_bugs()

        return {
            "total_commits": total_commits,
            "contributors": contributors,
            "cached_commits": len(self.commit_cache),
            "cached_lines": len(self.line_cache),
            "bug_predictions": len(predictions),
            "high_risk_files": len([p for p in predictions if p.confidence > 0.75]),
        }

    def export_timeline(self, output_file: str):
        """Export complete project timeline to JSON (best-effort, never crashes caller)."""
        timeline = {
            "exported_at": datetime.now().isoformat(),
            "repository": str(self.repo),
            "files": {},
        }

        if not self.git_available:
            try:
                with open(output_file, "w", encoding="utf-8") as f:
                    json.dump(timeline, f, indent=2)
            except Exception:
                pass
            return

        try:
            files_output = self._run_git("ls-files", "*.py")
            files = [f for f in files_output.split("\n") if f.strip()]
        except RuntimeError:
            files = []

        for file_path in files:
            history = self.get_file_history(file_path)

            if not history:
                timeline["files"][file_path] = {
                    "commits": 0,
                    "first_commit": None,
                    "last_commit": None,
                    "authors": [],
                    "recent_intents": [],
                }
                continue

            # history is newest first
            newest = history[0]
            oldest = history[-1]

            timeline["files"][file_path] = {
                "commits": len(history),
                "first_commit": oldest.date.isoformat(),
                "last_commit": newest.date.isoformat(),
                "authors": sorted({c.author for c in history}),
                "recent_intents": [c.message for c in history[:5]],
            }

        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(timeline, f, indent=2)
        except Exception:
            # Silent fail: temporal export must never kill the process.
            pass


# ======================================================================
# CLI ENTRYPOINT
# ======================================================================

if __name__ == "__main__":
    import sys

    repo = sys.argv[1] if len(sys.argv) > 1 else "."

    print("🕰️  Initializing Temporal Intelligence...")
    temporal = TemporalIntelligence(repo)

    stats = temporal.get_stats()
    print("\n📊 Stats:")
    print(f"  Commits: {stats['total_commits']}")
    print(f"  Contributors: {stats['contributors']}")
    print(f"  Bug predictions: {stats['bug_predictions']}")
    print(f"  High-risk files: {stats['high_risk_files']}")

    if len(sys.argv) > 2 and sys.argv[2] == "predict":
        print("\n🔮 Bug Predictions:")
        preds = temporal.predict_future_bugs()
        for i, pred in enumerate(preds[:5], 1):
            print(f"\n{i}. {pred.file_path}")
            print(f"   Confidence: {pred.confidence:.0%}")
            print(f"   Reason: {pred.reasoning}")
