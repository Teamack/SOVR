"""
Lightweight SOVR adapter for Claude Code integration.

Provides a minimal footprint interface for:
- Passive learning from Claude Code actions
- Context injection via learned patterns
- Query interface for MCP server

NO heavy components:
- No ForgeAgent (Claude generates code)
- No ExecutionSimulator (Claude handles testing)
- No DebateOrchestrator (Claude makes decisions)

Just: Learning + Context Retrieval
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime


class LightweightSOVR:
    """
    Minimal SOVR interface for Claude Code extension.

    Focus: Fast queries, passive learning, low memory footprint.
    """

    def __init__(self, project_root: Path, quiet: bool = True):
        self.project_root = Path(project_root)
        self.quiet = quiet
        self.devforge_dir = self.project_root / ".devforge"

        # Lazy-load heavy components only when needed
        self._memory = None
        self._grid = None
        self._semantic_indexer = None

        # Ensure .devforge exists
        self.devforge_dir.mkdir(exist_ok=True)
        (self.devforge_dir / "events").mkdir(exist_ok=True)
        (self.devforge_dir / "claude_code_observations").mkdir(exist_ok=True)

    @property
    def memory(self):
        """Lazy-load ProjectMemory."""
        if self._memory is None:
            try:
                from app.project_memory import ProjectMemory
                self._memory = ProjectMemory(
                    project_root=str(self.project_root),
                    semantic_indexer=self.semantic_indexer,
                    strict_schema=False,  # Allow flexible schemas for learning
                    enable_pii_scrub=True
                )
            except Exception as e:
                if not self.quiet:
                    print(f"Warning: Could not load ProjectMemory: {e}")
                # Provide minimal fallback
                self._memory = MinimalMemory(self.devforge_dir)
        return self._memory

    @property
    def grid(self):
        """Lazy-load MemoryGrid for fast context queries."""
        if self._grid is None:
            try:
                from app.memory.memory_grid import MemoryGrid
                self._grid = MemoryGrid(
                    project_root=str(self.project_root),
                    project_memory=self.memory,
                    temporal=None,  # Optional components
                    oracle=None,
                    impact=None,
                    indexer=self.semantic_indexer,
                    quiet=self.quiet
                )
            except Exception as e:
                if not self.quiet:
                    print(f"Warning: Could not load MemoryGrid: {e}")
                self._grid = None
        return self._grid

    @property
    def semantic_indexer(self):
        """Lazy-load SemanticIndexer."""
        if self._semantic_indexer is None:
            try:
                from app.memory.semantic_indexer import SemanticIndexer
                cache_dir = self.devforge_dir / "semantic_cache"
                cache_dir.mkdir(exist_ok=True)
                self._semantic_indexer = SemanticIndexer(cache_dir=cache_dir)
            except Exception as e:
                if not self.quiet:
                    print(f"Warning: Could not load SemanticIndexer: {e}")
                self._semantic_indexer = None
        return self._semantic_indexer

    # ========================================================================
    # QUERY INTERFACE (for MCP server)
    # ========================================================================

    def get_learned_patterns(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get top learned patterns by frequency and confidence."""
        try:
            patterns_data = self.memory.patterns

            # Sort by confidence * frequency
            patterns_list = []
            for pattern_id, pattern in patterns_data.items():
                score = pattern.get("confidence", 0) * pattern.get("frequency", 0)
                patterns_list.append({
                    "pattern_id": pattern_id,
                    "score": score,
                    **pattern
                })

            patterns_list.sort(key=lambda p: p["score"], reverse=True)
            return patterns_list[:limit]

        except Exception as e:
            if not self.quiet:
                print(f"Error getting learned patterns: {e}")
            return []

    def get_architectural_decisions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get architectural decisions from memory."""
        try:
            decisions_file = self.devforge_dir / "decisions.json"
            if not decisions_file.exists():
                return []

            with open(decisions_file, 'r', encoding='utf-8') as f:
                decisions_data = json.load(f)

            decisions_list = []
            for decision_id, decision in decisions_data.items():
                decisions_list.append({
                    "decision_id": decision_id,
                    **decision
                })

            # Sort by timestamp (most recent first)
            decisions_list.sort(
                key=lambda d: d.get("timestamp", ""),
                reverse=True
            )
            return decisions_list[:limit]

        except Exception as e:
            if not self.quiet:
                print(f"Error getting decisions: {e}")
            return []

    def get_pattern_by_id(self, pattern_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific pattern by ID."""
        try:
            patterns = self.memory.patterns
            pattern = patterns.get(pattern_id)
            if pattern:
                return {"pattern_id": pattern_id, **pattern}
            return None
        except Exception:
            return None

    def get_decision_by_id(self, decision_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific decision by ID."""
        try:
            decisions_file = self.devforge_dir / "decisions.json"
            if not decisions_file.exists():
                return None

            with open(decisions_file, 'r', encoding='utf-8') as f:
                decisions = json.load(f)

            decision = decisions.get(decision_id)
            if decision:
                return {"decision_id": decision_id, **decision}
            return None
        except Exception:
            return None

    def get_project_summary(self) -> str:
        """Get high-level project summary from learned context."""
        try:
            # Aggregate information from multiple sources
            summary_parts = []

            # 1. Top patterns
            patterns = self.get_learned_patterns(limit=10)
            if patterns:
                summary_parts.append("## Key Patterns\n")
                for p in patterns[:5]:
                    summary_parts.append(
                        f"- **{p.get('context', 'Unknown')}**: "
                        f"{p.get('frequency', 0)} uses, "
                        f"{p.get('confidence', 0):.0%} confidence\n"
                    )

            # 2. Recent decisions
            decisions = self.get_architectural_decisions(limit=5)
            if decisions:
                summary_parts.append("\n## Recent Architectural Decisions\n")
                for d in decisions:
                    summary_parts.append(f"- **{d.get('title', 'Unknown')}**\n")

            # 3. File hotspots (if grid available)
            if self.grid:
                try:
                    hotspots = self.grid.get_file_hotspots(limit=5)
                    if hotspots:
                        summary_parts.append("\n## High-Activity Files\n")
                        for file_path, score in hotspots:
                            summary_parts.append(f"- `{file_path}` (activity: {score:.0f})\n")
                except Exception:
                    pass

            if not summary_parts:
                return "No learned context available yet. SOVR learns from your development patterns over time."

            return "# Project Context (Learned by SOVR)\n\n" + "".join(summary_parts)

        except Exception as e:
            return f"Error generating project summary: {str(e)}"

    def query_patterns(
        self,
        file_path: Optional[str] = None,
        context: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Query learned patterns relevant to file or context."""
        try:
            all_patterns = self.get_learned_patterns(limit=50)

            if not all_patterns:
                return []

            # Filter by relevance
            relevant = []
            for pattern in all_patterns:
                relevance_score = 0.0

                # Match by file path
                if file_path and pattern.get("file_path"):
                    if file_path in pattern["file_path"]:
                        relevance_score += 2.0

                # Match by context keywords
                if context:
                    pattern_context = pattern.get("context", "").lower()
                    pattern_desc = pattern.get("description", "").lower()
                    context_lower = context.lower()

                    if context_lower in pattern_context:
                        relevance_score += 3.0
                    elif context_lower in pattern_desc:
                        relevance_score += 1.0

                # Base score from confidence and frequency
                relevance_score += pattern.get("confidence", 0) * 0.5
                relevance_score += min(pattern.get("frequency", 0) * 0.1, 1.0)

                if relevance_score > 0:
                    relevant.append({
                        **pattern,
                        "relevance_score": relevance_score
                    })

            # Sort by relevance
            relevant.sort(key=lambda p: p["relevance_score"], reverse=True)
            return relevant[:limit]

        except Exception as e:
            if not self.quiet:
                print(f"Error querying patterns: {e}")
            return []

    def get_similar_fixes(
        self,
        error_message: str,
        file_path: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Find similar past fixes using semantic search."""
        try:
            if not self.semantic_indexer:
                return []

            # Search in corrections
            corrections_file = self.devforge_dir / "corrections.json"
            if not corrections_file.exists():
                return []

            with open(corrections_file, 'r', encoding='utf-8') as f:
                corrections = json.load(f)

            # Simple keyword matching (can be enhanced with semantic search)
            similar_fixes = []
            error_keywords = set(error_message.lower().split())

            for correction_id, correction in corrections.items():
                correction_text = (
                    correction.get("error", "") + " " +
                    correction.get("fix", "")
                ).lower()

                # Calculate keyword overlap
                correction_keywords = set(correction_text.split())
                overlap = len(error_keywords & correction_keywords)

                if overlap > 2:  # At least 2 keywords in common
                    similar_fixes.append({
                        "correction_id": correction_id,
                        "description": correction.get("error", "Unknown"),
                        "solution": correction.get("fix", ""),
                        "file_path": correction.get("file_path", ""),
                        "timestamp": correction.get("timestamp", ""),
                        "similarity": overlap
                    })

            similar_fixes.sort(key=lambda f: f["similarity"], reverse=True)
            return similar_fixes[:5]

        except Exception as e:
            if not self.quiet:
                print(f"Error finding similar fixes: {e}")
            return []

    def build_context_prompt(self, focus_area: Optional[str] = None) -> str:
        """Build a context prompt with learned information."""
        try:
            parts = []
            parts.append("# SOVR Learned Context\n\n")
            parts.append(
                "The following context has been learned from your development patterns "
                "in this project:\n\n"
            )

            if focus_area:
                # Get patterns relevant to focus area
                patterns = self.query_patterns(context=focus_area, limit=5)
                if patterns:
                    parts.append(f"## Patterns for '{focus_area}'\n\n")
                    for p in patterns:
                        parts.append(f"- **{p.get('context', 'Unknown')}**\n")
                        if p.get('description'):
                            parts.append(f"  {p['description']}\n")
                    parts.append("\n")
            else:
                # General project context
                parts.append(self.get_project_summary())

            return "".join(parts)

        except Exception as e:
            return f"Error building context prompt: {str(e)}"

    def get_conventions_prompt(self) -> str:
        """Get project conventions learned from patterns."""
        try:
            parts = []
            parts.append("# Project Conventions (Learned)\n\n")

            # Get high-confidence patterns that represent conventions
            patterns = self.get_learned_patterns(limit=20)
            conventions = [
                p for p in patterns
                if p.get("confidence", 0) > 0.7 and p.get("frequency", 0) > 3
            ]

            if not conventions:
                return "No strong conventions learned yet. SOVR learns conventions as you code."

            # Group by context
            by_context = {}
            for conv in conventions:
                context = conv.get("context", "General")
                if context not in by_context:
                    by_context[context] = []
                by_context[context].append(conv)

            for context, convs in by_context.items():
                parts.append(f"## {context}\n\n")
                for conv in convs:
                    desc = conv.get("description", "No description")
                    parts.append(f"- {desc}\n")
                parts.append("\n")

            return "".join(parts)

        except Exception as e:
            return f"Error getting conventions: {str(e)}"

    # ========================================================================
    # PASSIVE LEARNING INTERFACE (for observer)
    # ========================================================================

    def log_observation(
        self,
        event_type: str,
        description: str,
        file_path: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Log an observation for passive learning."""
        try:
            observation = {
                "timestamp": datetime.now().isoformat(),
                "event_type": event_type,
                "description": description,
                "file_path": file_path,
                "metadata": metadata or {},
                "source": "claude_code"
            }

            # Write to observation log (processed later by background worker)
            obs_file = (
                self.devforge_dir /
                "claude_code_observations" /
                f"{datetime.now().strftime('%Y-%m-%d')}.jsonl"
            )

            with open(obs_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(observation) + "\n")

            # Also log to ProjectMemory for immediate availability
            if self._memory:
                self.memory.log_event(
                    event_type="claude_code_observation",
                    data=observation
                )

        except Exception as e:
            if not self.quiet:
                print(f"Error logging observation: {e}")


class MinimalMemory:
    """Minimal fallback memory when ProjectMemory isn't available."""

    def __init__(self, devforge_dir: Path):
        self.devforge_dir = devforge_dir
        self._patterns = None
        self._decisions = None

    @property
    def patterns(self) -> Dict[str, Any]:
        if self._patterns is None:
            try:
                memory_file = self.devforge_dir / "memory.json"
                if memory_file.exists():
                    with open(memory_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self._patterns = data.get("patterns", {})
                else:
                    self._patterns = {}
            except Exception:
                self._patterns = {}
        return self._patterns

    def log_event(self, event_type: str, data: Dict[str, Any]):
        """Minimal event logging."""
        try:
            events_dir = self.devforge_dir / "events"
            events_dir.mkdir(exist_ok=True)

            month_file = events_dir / f"{datetime.now().strftime('%Y-%m')}.jsonl"
            event = {
                "timestamp": time.time(),
                "event_type": event_type,
                **data
            }

            with open(month_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(event) + "\n")
        except Exception:
            pass
