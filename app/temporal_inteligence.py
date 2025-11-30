#!/usr/bin/env python3
"""
temporal_intelligence.py - Codebase Time Machine
Understands code as living timeline, tracks intent, predicts future issues
"""

import subprocess
import re
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import json


@dataclass
class CommitContext:
    """Rich context about a single commit"""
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
    """Complete history of a single line of code"""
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
    """Predicted future bug location"""
    file_path: str
    line_range: Tuple[int, int]
    confidence: float
    reasoning: str
    historical_pattern: str
    suggested_fix: Optional[str] = None


class TemporalIntelligence:
    """Git-based time machine for codebase understanding"""

    def __init__(self, repo_path: str):
        self.repo = Path(repo_path).resolve()
        self.cache_dir = self.repo / ".devforge" / "temporal_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.commit_cache: Dict[str, CommitContext] = {}
        self.line_cache: Dict[str, LineHistory] = {}
        
        # Verify git repo
        if not (self.repo / ".git").exists():
            raise ValueError(f"Not a git repository: {repo_path}")
    
    # ================================================================
    # GIT OPERATIONS
    # ================================================================
    
    def _run_git(self, *args, **kwargs) -> str:
        """Execute git command and return output"""
        result = subprocess.run(
            ["git"] + list(args),
            cwd=str(self.repo),
            capture_output=True,
            text=True,
            **kwargs
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"Git command failed: {result.stderr}")
        
        return result.stdout.strip()
    
    def get_file_history(self, file_path: str) -> List[CommitContext]:
        """Get complete commit history for a file"""
        try:
            log = self._run_git(
                "log",
                "--follow",
                "--pretty=format:%H|%an|%ad|%s",
                "--date=iso",
                "--numstat",
                "--",
                file_path
            )
        except RuntimeError:
            return []
        
        commits = []
        lines = log.split("\n")
        
        i = 0
        while i < len(lines):
            if not lines[i]:
                i += 1
                continue
            
            parts = lines[i].split("|")
            if len(parts) < 4:
                i += 1
                continue
            
            commit_hash, author, date_str, message = parts[0], parts[1], parts[2], "|".join(parts[3:])
            
            # Extract PR/issue numbers
            pr_match = re.search(r"#(\d+)", message)
            pr_number = pr_match.group(1) if pr_match else None
            
            issue_refs = re.findall(r"(?:fixes|closes|resolves)\s+#(\d+)", message, re.IGNORECASE)
            
            # Parse numstat (next line)
            insertions, deletions = 0, 0
            if i + 1 < len(lines) and "\t" in lines[i + 1]:
                stats = lines[i + 1].split("\t")
                if len(stats) >= 2:
                    try:
                        insertions = int(stats[0]) if stats[0] != "-" else 0
                        deletions = int(stats[1]) if stats[1] != "-" else 0
                    except ValueError:
                        pass
                i += 1
            
            commit = CommitContext(
                commit_hash=commit_hash,
                author=author,
                date=datetime.fromisoformat(date_str.replace(" ", "T")),
                message=message,
                files_changed=[file_path],
                insertions=insertions,
                deletions=deletions,
                pr_number=pr_number,
                issue_refs=issue_refs or []
            )
            
            commits.append(commit)
            self.commit_cache[commit_hash] = commit
            i += 1
        
        return commits
    
    def explain_line(self, file_path: str, line_number: int) -> LineHistory:
        """Get complete history and intent of a specific line"""
        cache_key = f"{file_path}:{line_number}"
        
        if cache_key in self.line_cache:
            return self.line_cache[cache_key]
        
        # Use git blame to find origin
        try:
            blame = self._run_git(
                "blame",
                "-L", f"{line_number},{line_number}",
                "--porcelain",
                file_path
            )
        except RuntimeError:
            # File or line doesn't exist
            return None
        
        lines = blame.split("\n")
        commit_hash = lines[0].split()[0]
        
        # Extract author and date from porcelain format
        author = ""
        date = None
        for line in lines:
            if line.startswith("author "):
                author = line.replace("author ", "")
            elif line.startswith("author-time "):
                timestamp = int(line.replace("author-time ", ""))
                date = datetime.fromtimestamp(timestamp)
        
        # Get current line content
        try:
            content = self._run_git("show", f"HEAD:{file_path}")
            current_lines = content.split("\n")
            current_content = current_lines[line_number - 1] if line_number <= len(current_lines) else ""
        except RuntimeError:
            current_content = ""
        
        # Get full commit context
        if commit_hash not in self.commit_cache:
            try:
                commit_info = self._run_git("show", "--pretty=format:%an|%ad|%s", "--date=iso", "-s", commit_hash)
                parts = commit_info.split("|")
                commit_author, commit_date, commit_message = parts[0], parts[1], "|".join(parts[2:])
                
                self.commit_cache[commit_hash] = CommitContext(
                    commit_hash=commit_hash,
                    author=commit_author,
                    date=datetime.fromisoformat(commit_date.replace(" ", "T")),
                    message=commit_message,
                    files_changed=[file_path],
                    insertions=0,
                    deletions=0
                )
            except RuntimeError:
                pass
        
        commit_context = self.commit_cache.get(commit_hash)
        
        # Get modifications to this line over time
        modifications = []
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
            intent=intent
        )
        
        self.line_cache[cache_key] = history
        return history
    
    # ================================================================
    # BUG ARCHAEOLOGY
    # ================================================================
    
    def find_bug_introduction(self, bug_pattern: str, file_path: str) -> Optional[CommitContext]:
        """Binary search through history to find when bug was introduced"""
        commits = self.get_file_history(file_path)
        
        if not commits:
            return None
        
        # Binary search through commits
        left, right = 0, len(commits) - 1
        bug_commit = None
        
        while left <= right:
            mid = (left + right) // 2
            commit = commits[mid]
            
            # Check if bug exists in this commit
            try:
                content = self._run_git("show", f"{commit.commit_hash}:{file_path}")
                has_bug = bug_pattern in content
                
                if has_bug:
                    bug_commit = commit
                    left = mid + 1  # Bug exists, search later
                else:
                    right = mid - 1  # No bug, search earlier
            except RuntimeError:
                right = mid - 1
        
        return bug_commit
    
    def predict_future_bugs(self) -> List[BugPrediction]:
        """Predict where bugs are likely to appear based on historical patterns"""
        predictions = []
        
        # Get all Python files
        try:
            files = self._run_git("ls-files", "*.py").split("\n")
        except RuntimeError:
            return []
        
        for file_path in files:
            if not file_path:
                continue
            
            history = self.get_file_history(file_path)
            
            if len(history) < 3:
                continue
            
            # Analyze commit patterns
            recent_commits = history[:10]
            
            # Pattern 1: High churn rate (many recent changes)
            if len(recent_commits) >= 5:
                recent_dates = [c.date for c in recent_commits]
                if recent_dates[0] - recent_dates[-1] < timedelta(days=7):
                    predictions.append(BugPrediction(
                        file_path=file_path,
                        line_range=(1, 9999),
                        confidence=0.7,
                        reasoning="High churn rate: 5+ commits in 7 days suggests unstable code",
                        historical_pattern="rapid_changes"
                    ))
            
            # Pattern 2: Bug fix followed by more bug fixes (cascade)
            bug_fix_words = ["fix", "bug", "issue", "error", "crash", "fail"]
            bug_fixes = [c for c in recent_commits if any(word in c.message.lower() for word in bug_fix_words)]
            
            if len(bug_fixes) >= 3:
                predictions.append(BugPrediction(
                    file_path=file_path,
                    line_range=(1, 9999),
                    confidence=0.8,
                    reasoning=f"Bug cascade pattern: {len(bug_fixes)} bug fixes in recent history",
                    historical_pattern="bug_cascade",
                    suggested_fix="Consider refactoring this module"
                ))
            
            # Pattern 3: Large commits (>200 lines changed)
            large_commits = [c for c in recent_commits if c.insertions + c.deletions > 200]
            
            if large_commits:
                predictions.append(BugPrediction(
                    file_path=file_path,
                    line_range=(1, 9999),
                    confidence=0.6,
                    reasoning="Large recent commit suggests hasty changes",
                    historical_pattern="large_commit"
                ))
        
        return sorted(predictions, key=lambda p: p.confidence, reverse=True)
    
    # ================================================================
    # CONTEXT GENERATION
    # ================================================================
    
    def get_context_for_task(self, task_description: str) -> str:
        """Generate temporal context for a development task"""
        # Find relevant files based on task keywords
        keywords = task_description.lower().split()
        
        try:
            all_files = self._run_git("ls-files", "*.py").split("\n")
        except RuntimeError:
            return "No git history available"
        
        relevant_files = []
        for file_path in all_files:
            if not file_path:
                continue
            
            if any(keyword in file_path.lower() for keyword in keywords):
                relevant_files.append(file_path)
        
        if not relevant_files:
            # Fall back to recently modified files
            try:
                recent = self._run_git("diff", "--name-only", "HEAD~10..HEAD").split("\n")
                relevant_files = [f for f in recent if f.endswith(".py")][:3]
            except RuntimeError:
                return "No relevant history found"
        
        context_parts = ["TEMPORAL CONTEXT:", ""]
        
        for file_path in relevant_files[:5]:
            history = self.get_file_history(file_path)
            
            if not history:
                continue
            
            context_parts.append(f"FILE: {file_path}")
            context_parts.append(f"  Last modified: {history[0].date.strftime('%Y-%m-%d %H:%M')}")
            context_parts.append(f"  Author: {history[0].author}")
            context_parts.append(f"  Last change: {history[0].message}")
            context_parts.append(f"  Total commits: {len(history)}")
            
            # Add recent intents
            if len(history) > 1:
                context_parts.append("  Recent changes:")
                for commit in history[1:4]:
                    context_parts.append(f"    - {commit.date.strftime('%Y-%m-%d')}: {commit.message}")
            
            context_parts.append("")
        
        # Add bug predictions
        predictions = self.predict_future_bugs()
        relevant_predictions = [p for p in predictions if any(f in p.file_path for f in relevant_files)]
        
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
    # UTILITIES
    # ================================================================
    
    def get_stats(self) -> Dict:
        """Get temporal intelligence statistics"""
        try:
            total_commits = len(self._run_git("rev-list", "--all", "--count").split("\n"))
        except RuntimeError:
            total_commits = 0
        
        try:
            contributors = len(self._run_git("log", "--format=%an", "|", "sort", "-u").split("\n"))
        except RuntimeError:
            contributors = 0
        
        predictions = self.predict_future_bugs()
        
        return {
            "total_commits": total_commits,
            "contributors": contributors,
            "cached_commits": len(self.commit_cache),
            "cached_lines": len(self.line_cache),
            "bug_predictions": len(predictions),
            "high_risk_files": len([p for p in predictions if p.confidence > 0.75])
        }
    
    def export_timeline(self, output_file: str):
        """Export complete project timeline to JSON"""
        try:
            files = self._run_git("ls-files", "*.py").split("\n")
        except RuntimeError:
            files = []
        
        timeline = {
            "exported_at": datetime.now().isoformat(),
            "repository": str(self.repo),
            "files": {}
        }
        
        for file_path in files:
            if not file_path:
                continue
            
            history = self.get_file_history(file_path)
            
            timeline["files"][file_path] = {
                "commits": len(history),
                "first_commit": history[-1].date.isoformat() if history else None,
                "last_commit": history[0].date.isoformat() if history else None,
                "authors": list(set(c.author for c in history)),
                "recent_intents": [c.message for c in history[:5]]
            }
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(timeline, f, indent=2)


if __name__ == "__main__":
    import sys
    
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    
    print("🕰️  Initializing Temporal Intelligence...")
    temporal = TemporalIntelligence(repo)
    
    stats = temporal.get_stats()
    print(f"\n📊 Stats:")
    print(f"  Commits: {stats['total_commits']}")
    print(f"  Contributors: {stats['contributors']}")
    print(f"  Bug predictions: {stats['bug_predictions']}")
    print(f"  High-risk files: {stats['high_risk_files']}")
    
    if len(sys.argv) > 2:
        if sys.argv[2] == "predict":
            print("\n🔮 Bug Predictions:")
            predictions = temporal.predict_future_bugs()
            for i, pred in enumerate(predictions[:5], 1):
                print(f"\n{i}. {pred.file_path}")
                print(f"   Confidence: {pred.confidence:.0%}")
                print(f"   Reason: {pred.reasoning}")