#!/usr/bin/env python3
"""
project_memory.py - Research-grade Project Memory Grid for SOVR

This implements a multi-layer memory fabric:

Layer 0 – Canonical Event Log (JSONL + hash chain)
Layer 1 – Structured Grid (patterns, outcomes, episodes)
Layer 1.5 – Temporal Layer (episodes, recency, flows)
Layer 2 – Optional Semantic Layer (pluggable indexer)

Design constraints:
    * PII-free as far as possible (best-effort scrubbing)
    * Offline-first, file-backed, no cloud calls
    * Append-only event history under .devforge/events/YYYY-MM.jsonl
    * Hash chains per log for tamper detection
    * Path-safe (no traversal, no out-of-root paths)
    * Backwards-compatible with existing ProjectMemory API

This module is the canonical memory interface for:
    - DevAgentNuclear / dev_nuclear / nuclear_dev
    - memory_cli.py
    - ExpertAssistant
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


# ================================================================
# LIGHTWEIGHT SCHEMA / CONSTANTS
# ================================================================

# Minimal required keys for known event kinds.
EVENT_REQUIRED_FIELDS: Dict[str, List[str]] = {
    "patch_attempt": ["agent", "files", "patch_id", "status"],
    "patch_success": ["agent", "files", "patch_id", "status"],
    "patch_rejected": ["agent", "files", "patch_id", "status"],
    "simulation_result": ["status", "error_summary"],
    "oracle_issue": ["title", "severity"],
    "impact_assessment": ["files", "summary"],
    # New event kinds for memory system upgrade
    "semantic_index_update": ["indexed_count"],
    "episode_closed": ["episode_id", "success"],
    "memory_query": ["query_type", "results_count"],
    "decay_adjustment": ["file_path", "old_decay", "new_decay"],
}

# Fields that might contain PII and should be scrubbed best-effort.
PII_SENSITIVE_FIELDS = {
    "error_summary",
    "error_details",
    "notes",
    "title",
    "summary",
    "description",
}

PII_PATTERNS = [
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),  # email
    re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b"),  # IPv4
    re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b"),  # phone-like
]


# ================================================================
# LEGACY STRUCTURES (COMPATIBILITY)
# ================================================================


@dataclass
class CodePattern:
    pattern_id: str
    name: str
    context: str
    ai_version: str
    human_version: str
    frequency: int
    confidence: float
    created_at: str
    last_used: str
    tags: List[str]

    def matches(self, code: str) -> bool:
        return self.context.lower() in code.lower()


@dataclass
class ArchitecturalDecision:
    decision_id: str
    title: str
    decision: str
    reason: str
    examples: List[str]
    created_at: str
    created_by: str
    tags: List[str]


@dataclass
class Correction:
    correction_id: str
    file_path: str
    ai_code: str
    human_code: str
    context: str
    timestamp: str
    applied: bool


# ================================================================
# NEW GRID-LEVEL + TEMPORAL STRUCTURES
# ================================================================


@dataclass
class FailurePattern:
    """
    Learned failure signature from repeated simulation / runtime errors.

    fingerprint is a stable hash of (error_summary, file_path) so we can
    quickly deduplicate. occurrences tracks how many times we've seen it.
    """
    pattern_id: str
    error_class: str
    symbol: str
    file_path: str
    fingerprint: str
    occurrences: int
    last_seen: str
    tags: List[str]


@dataclass
class PatchOutcome:
    """
    Aggregated view of a patch's lifecycle.
    """
    patch_id: str
    status: str          # "sim_failed", "applied", "rejected", ...
    files: List[str]
    error_fingerprint: Optional[str]
    attempts: int
    agent: str           # "A", "B", "C", ...


@dataclass
class EpisodeSummary:
    """
    Temporal aggregation of a related sequence of events.
    Typically tied to a patch_id or correlation_id.
    """
    episode_id: str
    correlation_id: str
    patch_id: Optional[str]
    agent: Optional[str]
    file_paths: List[str]
    start_ts: str
    end_ts: str
    event_ids: List[str]
    kinds: Dict[str, int]
    failure_count: int
    success: bool

    @property
    def duration_seconds(self) -> float:
        try:
            start = datetime.fromisoformat(self.start_ts.replace("Z", "+00:00"))
            end = datetime.fromisoformat(self.end_ts.replace("Z", "+00:00"))
            return max(0.0, (end - start).total_seconds())
        except Exception:
            return 0.0


# ================================================================
# PROJECT MEMORY GRID + TEMPORAL LAYER
# ================================================================


class ProjectMemory:
    """
    Research-grade Project-level memory grid.

    Layer 0 (Event Log):
        JSONL files under .devforge/events/YYYY-MM.jsonl
        Each line is a single event dict:
            { "id": str, "ts": iso8601, "kind": str, ... }
        Events are chained via hash/prev_hash for integrity.

    Layer 1 (Grid):
        Aggregates derived from the log:
            - preferences, decisions, patterns, corrections
            - failure_patterns
            - patch_outcomes

    Layer 1.5 (Temporal):
        Episodes inferred from correlation_id / patch_id:
            - durations
            - outcome (success/failure)
            - relevant files and kinds
            - recency-weighted scoring

    Layer 2 (Semantic, Optional):
        semantic_indexer with:
            - index_code(text: str, identifier: str) -> None
            - search(query: str, top_k: int = 5) -> List[str]
    """

    # ---------------------------
    # INIT / LOAD
    # ---------------------------

    def __init__(
        self,
        project_root: str,
        semantic_indexer: Optional[Any] = None,
        strict_schema: bool = True,
        enable_pii_scrub: bool = True,
    ) -> None:
        self.root = Path(project_root).resolve()
        self.memory_dir = self.root / ".devforge"
        self.memory_dir.mkdir(exist_ok=True)

        # Legacy files
        self.memory_file = self.memory_dir / "memory.json"
        self.patterns_dir = self.memory_dir / "patterns"
        self.decisions_file = self.memory_dir / "decisions.json"
        self.corrections_file = self.memory_dir / "corrections.json"

        self.patterns_dir.mkdir(exist_ok=True)

        # Event log directory
        self.events_dir = self.memory_dir / "events"
        self.events_dir.mkdir(exist_ok=True)

        # Optional indices for temporal summaries
        self.episodes_dir = self.memory_dir / "episodes"
        self.episodes_dir.mkdir(exist_ok=True)
        self.episodes_index_file = self.episodes_dir / "episodes_index.json"

        # Legacy caches
        self.patterns: Dict[str, CodePattern] = {}
        self.decisions: Dict[str, ArchitecturalDecision] = {}
        self.corrections: List[Correction] = []
        self.preferences: Dict[str, Any] = {}

        # Grid-level caches
        self._failure_patterns: Dict[str, FailurePattern] = {}  # by fingerprint
        self._patch_outcomes: Dict[str, PatchOutcome] = {}      # by patch_id

        # Temporal layer caches
        self._episodes_by_corr: Dict[str, EpisodeSummary] = {}  # by correlation_id
        self._episodes_by_id: Dict[str, EpisodeSummary] = {}    # by episode_id

        # Query indexes for fast lookups
        self._file_event_index: Dict[str, List[str]] = {}      # file_path -> [event_ids]
        self._error_class_index: Dict[str, List[str]] = {}     # error_class -> [event_ids]

        # Temporal decay configuration
        self.default_decay_minutes: float = 60.0
        self._file_decay_overrides: Dict[str, float] = {}      # file_path -> custom decay

        # Semantic layer - auto-create if not provided
        if semantic_indexer is not None:
            self.semantic_indexer = semantic_indexer
        else:
            try:
                from app.memory.semantic_indexer import SemanticIndexer
                semantic_cache = self.memory_dir / "semantic_cache"
                self.semantic_indexer = SemanticIndexer(semantic_cache)
            except ImportError:
                self.semantic_indexer = None

        # Hardening knobs
        self.strict_schema = strict_schema
        self.enable_pii_scrub = enable_pii_scrub

        # Hash-chain cache: last hash per events file
        self._event_file_last_hash: Dict[Path, str] = {}

        # Load legacy state + bootstrap aggregates and temporal summaries
        self._load_legacy_state()
        self._bootstrap_from_existing_events()

    # ============================================================
    # LAYER 0 – EVENT LOG (HASH-CHAINED, PATH-SAFE, PII-SCRUBBED)
    # ============================================================

    def _now_utc(self) -> datetime:
        return datetime.now(timezone.utc)

    def _events_file_for(self, ts: datetime) -> Path:
        """Return the JSONL file for a given timestamp (monthly rotation)."""
        suffix = ts.strftime("%Y-%m")  # e.g. 2025-11
        return self.events_dir / f"{suffix}.jsonl"

    # --------------- PATH SAFETY ---------------

    def _sanitize_file_path(self, p: str) -> str:
        """
        Normalize a file path to be safely within the project root.

        If the path escapes the root, return 'INVALID_PATH'.
        """
        try:
            candidate = (self.root / p).resolve()
            if not str(candidate).startswith(str(self.root)):
                return "INVALID_PATH"
            return str(candidate.relative_to(self.root))
        except Exception:
            return "INVALID_PATH"

    def _sanitize_files_field(self, files: Any) -> List[str]:
        if not files:
            return []
        if not isinstance(files, list):
            files = [files]
        sanitized: List[str] = []
        for f in files:
            s = self._sanitize_file_path(str(f))
            sanitized.append(s)
        return sanitized

    # --------------- PII SCRUBBING ---------------

    def _scrub_pii_in_text(self, text: str) -> str:
        if not text:
            return text
        result = text
        for pat in PII_PATTERNS:
            result = pat.sub("[REDACTED]", result)
        return result

    def _scrub_pii_in_event(self, event: Dict[str, Any]) -> None:
        if not self.enable_pii_scrub:
            return
        for key in list(event.keys()):
            if key in PII_SENSITIVE_FIELDS and isinstance(event[key], str):
                event[key] = self._scrub_pii_in_text(event[key])

    # --------------- SCHEMA VALIDATION ---------------

    def _validate_event_schema(self, event: Dict[str, Any]) -> None:
        kind = str(event.get("kind", "")).strip()
        if not kind:
            raise ValueError("event['kind'] must be a non-empty string")

        required = EVENT_REQUIRED_FIELDS.get(kind)
        if not required:
            return  # unknown kinds are allowed, but minimally must have 'kind'

        missing = [k for k in required if k not in event]
        if missing and self.strict_schema:
            raise ValueError(
                f"Event kind '{kind}' missing required fields: {missing}"
            )

    # --------------- HASH CHAINING ---------------

    def _get_last_hash_for_file(self, events_file: Path) -> str:
        """
        Retrieve the last event hash for a given log file, scanning once if needed.
        """
        cached = self._event_file_last_hash.get(events_file)
        if cached is not None:
            return cached

        if not events_file.exists():
            self._event_file_last_hash[events_file] = ""
            return ""

        last_hash = ""
        try:
            with open(events_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    last_hash = str(ev.get("hash", last_hash))
        except OSError:
            last_hash = ""

        self._event_file_last_hash[events_file] = last_hash
        return last_hash

    def _compute_event_hash(self, event: Dict[str, Any], prev_hash: str) -> str:
        data = json.dumps(event, sort_keys=True, ensure_ascii=False)
        payload = (prev_hash or "") + "|" + data
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    # --------------- LOCKING ---------------

    def _acquire_lock(self, events_file: Path, timeout_seconds: float = 5.0) -> Optional[Path]:
        """
        Simple advisory lock using a ".lock" file with O_EXCL.
        Not bulletproof globally but enough to protect from local races.
        """
        lock_path = events_file.with_suffix(events_file.suffix + ".lock")
        deadline = self._now_utc() + timedelta(seconds=timeout_seconds)
        while self._now_utc() < deadline:
            try:
                fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return lock_path
            except FileExistsError:
                # brief backoff
                time_left = (deadline - self._now_utc()).total_seconds()
                if time_left <= 0:
                    break
        return None

    def _release_lock(self, lock_path: Optional[Path]) -> None:
        if not lock_path:
            return
        try:
            os.remove(lock_path)
        except OSError:
            pass

    # --------------- ID / TS ENFORCEMENT ---------------

    def _ensure_event_id(self, event: Dict[str, Any]) -> str:
        if "id" in event and isinstance(event["id"], str) and event["id"].strip():
            return event["id"]
        raw = (
            f"{event.get('ts', '')}"
            f"{event.get('kind', '')}"
            f"{event.get('patch_id', '')}"
            f"{event.get('error_summary', '')}"
        )
        eid = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
        event["id"] = eid
        return eid

    def _ensure_event_ts(self, event: Dict[str, Any]) -> str:
        if "ts" in event and isinstance(event["ts"], str) and event["ts"].strip():
            return event["ts"]
        ts = self._now_utc().isoformat().replace("+00:00", "Z")
        event["ts"] = ts
        return ts

    # --------------- CORE WRITE PATH ---------------

    def record_event(self, event: Dict[str, Any]) -> str:
        """
        Record a low-level event into the JSONL log and update grid/temporal aggregates.

        Expected fields (not all required, but commonly used):
            kind: str
            agent: str
            files: List[str]
            patch_id: str
            status: str
            error_summary: str
            error_details: str
            tags: List[str]
            correlation_id: str (optional but preferred)

        This is the ONLY write-path Dev_Nuclear, patchers, Oracle, etc.
        should use for recording activity.
        """
        if not isinstance(event, dict):
            raise TypeError("event must be a dict")

        # Validate minimal schema
        self._validate_event_schema(event)

        # Normalize timestamp + id
        ts_str = self._ensure_event_ts(event)
        eid = self._ensure_event_id(event)

        # Sanitize files and scrub PII
        event["files"] = self._sanitize_files_field(event.get("files"))
        self._scrub_pii_in_event(event)

        # Correlation id: prefer explicit; else default to patch_id
        corr_id = event.get("correlation_id") or event.get("patch_id")
        if corr_id:
            event["correlation_id"] = str(corr_id)

        # Append to JSONL with hash chain
        ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        events_file = self._events_file_for(ts)

        prev_hash = self._get_last_hash_for_file(events_file)
        event["prev_hash"] = prev_hash
        event_hash = self._compute_event_hash(event, prev_hash)
        event["hash"] = event_hash

        line = json.dumps(event, ensure_ascii=False)

        lock_path: Optional[Path] = None
        try:
            lock_path = self._acquire_lock(events_file)
            with open(events_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            self._event_file_last_hash[events_file] = event_hash
        finally:
            self._release_lock(lock_path)

        # Update in-memory aggregates + temporal summaries + query indexes
        self._ingest_event_into_grid(event)
        self._ingest_event_into_temporal_layer(event)
        self._update_query_indexes(event)

        # Persist episode index on success events (fast startup optimization)
        kind = event.get("kind", "")
        if kind == "patch_success":
            self._persist_episodes()

        # Optional semantic indexing
        if self.semantic_indexer is not None:
            summary_parts = [
                str(event.get("kind", "")),
                str(event.get("status", "")),
                str(event.get("error_summary", "")),
                " ".join(event.get("tags", []) or []),
                " ".join(event.get("files", []) or []),
            ]
            summary = " | ".join(part for part in summary_parts if part)
            try:
                if summary.strip():
                    self.semantic_indexer.index_code(summary, identifier=eid)
            except Exception:
                # Semantic failure must never affect core logging.
                pass

        return eid

    # --------------- EVENT STREAMING ---------------

    def load_events(
        self,
        kind: Optional[str] = None,
        limit: Optional[int] = None,
        reverse: bool = True,
    ) -> Iterable[Dict[str, Any]]:
        """
        Stream events from the JSONL log.

        Args:
            kind:     Optional filter on event["kind"]
            limit:    Optional max number of events
            reverse:  If True, iterate newest-first (default)
        """
        files = sorted(self.events_dir.glob("*.jsonl"))
        if reverse:
            files = list(reversed(files))

        count = 0
        for path in files:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
            except OSError:
                continue

            if reverse:
                lines = list(reversed(lines))

            for line in lines:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if kind and event.get("kind") != kind:
                    continue

                yield event
                count += 1
                if limit is not None and count >= limit:
                    return

    # ============================================================
    # LAYER 1 – GRID AGGREGATION
    # ============================================================

    def _load_legacy_state(self) -> None:
        """Load legacy patterns / decisions / corrections / preferences."""
        if self.memory_file.exists():
            try:
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.preferences = data.get("preferences", {})
            except (OSError, json.JSONDecodeError):
                self.preferences = {}

        if self.decisions_file.exists():
            try:
                with open(self.decisions_file, "r", encoding="utf-8") as f:
                    decisions_data = json.load(f)
                self.decisions = {
                    k: ArchitecturalDecision(**v) for k, v in decisions_data.items()
                }
            except (OSError, json.JSONDecodeError):
                self.decisions = {}

        if self.corrections_file.exists():
            try:
                with open(self.corrections_file, "r", encoding="utf-8") as f:
                    corrections_data = json.load(f)
                self.corrections = [Correction(**c) for c in corrections_data]
            except (OSError, json.JSONDecodeError):
                self.corrections = []

        for pattern_file in self.patterns_dir.glob("*.json"):
            try:
                with open(pattern_file, "r", encoding="utf-8") as f:
                    pattern_data = json.load(f)
                pattern = CodePattern(**pattern_data)
                self.patterns[pattern.pattern_id] = pattern
            except (OSError, json.JSONDecodeError):
                continue

    def _bootstrap_from_existing_events(self) -> None:
        """
        Load from episode index if valid, else rebuild from event logs.
        Also rebuilds query indexes.
        """
        # Try fast path: load episodes from persisted index
        episodes_loaded = self._load_episodes_from_index()

        # Always rebuild grid and query indexes from events
        for event in self.load_events(reverse=False):  # oldest → newest
            self._ingest_event_into_grid(event)
            self._update_query_indexes(event)
            if not episodes_loaded:
                self._ingest_event_into_temporal_layer(event)

        # Persist episodes for next startup if we rebuilt them
        if not episodes_loaded and self._episodes_by_id:
            self._persist_episodes()

    def _ingest_event_into_grid(self, event: Dict[str, Any]) -> None:
        """Update FailurePattern / PatchOutcome caches from a single event."""
        kind = event.get("kind", "")
        status = event.get("status", "")
        files = self._sanitize_files_field(event.get("files") or [])

        # Failure patterns from malformed sims / runs
        if kind in {"patch_attempt", "simulation_result"} and status in {
            "sim_failed",
            "failed",
        }:
            error_summary = str(event.get("error_summary", "")).strip()
            file_path = str(files[0]) if files else ""
            fingerprint = self._fingerprint_error(error_summary, file_path)
            error_class, symbol = self._parse_error_signature(error_summary)

            now_iso = self._now_utc().isoformat().replace("+00:00", "Z")
            if fingerprint in self._failure_patterns:
                fp = self._failure_patterns[fingerprint]
                fp.occurrences += 1
                fp.last_seen = now_iso
                tags = set(fp.tags)
                tags.update(event.get("tags", []) or [])
                fp.tags = sorted(tags)
            else:
                pattern_id = hashlib.sha256(
                    fingerprint.encode("utf-8")
                ).hexdigest()[:12]
                self._failure_patterns[fingerprint] = FailurePattern(
                    pattern_id=pattern_id,
                    error_class=error_class,
                    symbol=symbol,
                    file_path=file_path,
                    fingerprint=fingerprint,
                    occurrences=1,
                    last_seen=now_iso,
                    tags=list(event.get("tags", []) or []),
                )

        # Patch outcomes
        patch_id = event.get("patch_id")
        if patch_id:
            patch_id = str(patch_id)
            agent = str(event.get("agent", "") or "")
            error_summary = str(event.get("error_summary", "")).strip()
            file_path = str(files[0]) if files else ""
            error_fingerprint = (
                self._fingerprint_error(error_summary, file_path)
                if error_summary
                else None
            )

            if patch_id in self._patch_outcomes:
                outcome = self._patch_outcomes[patch_id]
                outcome.status = status or outcome.status
                outcome.files = sorted(set(outcome.files).union(files))
                outcome.error_fingerprint = (
                    error_fingerprint or outcome.error_fingerprint
                )
                outcome.attempts += 1
                if agent:
                    outcome.agent = agent
            else:
                self._patch_outcomes[patch_id] = PatchOutcome(
                    patch_id=patch_id,
                    status=status or "unknown",
                    files=list(files),
                    error_fingerprint=error_fingerprint,
                    attempts=1,
                    agent=agent or "unknown",
                )

    def _update_query_indexes(self, event: Dict[str, Any]) -> None:
        """Update file and error class indexes from a single event."""
        eid = str(event.get("id", ""))
        if not eid:
            return

        # Update file index
        files = self._sanitize_files_field(event.get("files") or [])
        for file_path in files:
            if file_path not in self._file_event_index:
                self._file_event_index[file_path] = []
            self._file_event_index[file_path].append(eid)

        # Update error class index
        error_summary = str(event.get("error_summary", "")).strip()
        if error_summary:
            error_class, _ = self._parse_error_signature(error_summary)
            if error_class not in self._error_class_index:
                self._error_class_index[error_class] = []
            self._error_class_index[error_class].append(eid)

    @staticmethod
    def _fingerprint_error(error_summary: str, file_path: str) -> str:
        """
        Compute a stable fingerprint for an error summary + file.
        """
        key = f"{file_path}::{error_summary.strip().lower()}"
        return hashlib.sha256(key.encode("utf-8")).hexdigest()

    @staticmethod
    def _parse_error_signature(error_summary: str) -> Tuple[str, str]:
        """
        Heuristic extraction of (error_class, symbol) from an error line.
        Handles Python, some JS-style and generic cases.
        """
        text = error_summary.strip()
        if not text:
            return "Error", "unknown"

        # First split by colon for class
        if ":" in text:
            error_class, rest = text.split(":", 1)
            error_class = error_class.strip()
        else:
            error_class, rest = "Error", text

        symbol = rest.strip()

        # Python "has no attribute"
        if "has no attribute" in symbol:
            parts = symbol.split("has no attribute", 1)[0].strip().split()
            obj = parts[-1] if parts else "unknown"
            attr = "unknown"
            if "'" in symbol:
                try:
                    attr = symbol.split("'", 2)[1]
                except Exception:
                    attr = "unknown"
            symbol = f"{obj}.{attr}"

        # JS-style "at func (file:line:col)"
        elif " at " in symbol and "(" in symbol and ")" in symbol:
            try:
                pre, _loc = symbol.split("(", 1)
                if " at " in pre:
                    _, func = pre.split(" at ", 1)
                    symbol = func.strip()
            except Exception:
                pass

        return error_class or "Error", symbol or "unknown"

    # ============================================================
    # LAYER 1.5 – TEMPORAL EPISODES
    # ============================================================

    def _ingest_event_into_temporal_layer(self, event: Dict[str, Any]) -> None:
        """
        Update episodic summaries based on correlation_id / patch_id.
        """
        ts = str(event.get("ts", "")).strip()
        eid = str(event.get("id", "")).strip()
        kind = str(event.get("kind", "")).strip()
        agent = str(event.get("agent", "") or "").strip()
        corr_id = str(event.get("correlation_id", "") or "").strip()
        patch_id = str(event.get("patch_id", "") or "").strip() or None
        files = self._sanitize_files_field(event.get("files") or [])

        if not corr_id and patch_id:
            corr_id = patch_id
        if not corr_id:
            return  # cannot form an episode without correlation

        episode = self._episodes_by_corr.get(corr_id)

        if episode is None:
            ep_id_raw = f"{corr_id}:{ts}"
            episode_id = hashlib.sha256(ep_id_raw.encode("utf-8")).hexdigest()[:16]
            episode = EpisodeSummary(
                episode_id=episode_id,
                correlation_id=corr_id,
                patch_id=patch_id,
                agent=agent or None,
                file_paths=list(sorted(set(files))),
                start_ts=ts,
                end_ts=ts,
                event_ids=[eid] if eid else [],
                kinds={kind: 1} if kind else {},
                failure_count=1 if kind in {"patch_attempt", "simulation_result"}
                and event.get("status") in {"failed", "sim_failed"} else 0,
                success=kind in {"patch_success"},
            )
            self._episodes_by_corr[corr_id] = episode
            self._episodes_by_id[episode.episode_id] = episode
        else:
            # update existing
            episode.end_ts = ts or episode.end_ts
            if eid:
                episode.event_ids.append(eid)
            if kind:
                episode.kinds[kind] = episode.kinds.get(kind, 0) + 1
            episode.file_paths = sorted(
                set(episode.file_paths).union(files)
            )
            if kind in {"patch_attempt", "simulation_result"} and event.get(
                "status"
            ) in {"failed", "sim_failed"}:
                episode.failure_count += 1
            if kind == "patch_success":
                episode.success = True
            if not episode.agent and agent:
                episode.agent = agent

    # --------------- TEMPORAL QUERIES ---------------

    def get_episode_by_id(self, episode_id: str) -> Optional[EpisodeSummary]:
        return self._episodes_by_id.get(str(episode_id))

    def get_episodes(
        self,
        limit: int = 50,
        success: Optional[bool] = None,
        file_path: Optional[str] = None,
    ) -> List[EpisodeSummary]:
        """
        Return recent episodes optionally filtered by success flag or file involvement.
        """
        eps = list(self._episodes_by_id.values())

        if success is not None:
            eps = [e for e in eps if e.success is success]

        if file_path:
            fp = self._sanitize_file_path(file_path)
            eps = [e for e in eps if fp in e.file_paths]

        eps_sorted = sorted(
            eps,
            key=lambda e: e.end_ts,
            reverse=True,
        )
        return eps_sorted[:limit]

    def _recency_weight(
        self,
        ts_iso: str,
        now: Optional[datetime] = None,
        half_life_minutes: Optional[float] = None,
        file_path: Optional[str] = None,
    ) -> float:
        """
        Exponential recency decay weight in [0,1].
        Uses file-specific decay if available.
        """
        # Determine half-life: file-specific override > explicit > default
        if half_life_minutes is None:
            if file_path and file_path in self._file_decay_overrides:
                half_life_minutes = self._file_decay_overrides[file_path]
            else:
                half_life_minutes = self.default_decay_minutes

        try:
            ts = datetime.fromisoformat(ts_iso.replace("Z", "+00:00"))
        except Exception:
            return 0.0

        now = now or self._now_utc()
        age_minutes = max(
            0.0, (now - ts.replace(tzinfo=timezone.utc)).total_seconds() / 60.0
        )
        if half_life_minutes <= 0:
            return 1.0
        # w = 0.5 ^ (age / half_life)
        return 0.5 ** (age_minutes / half_life_minutes)

    def learn_optimal_decay(self, file_path: str) -> float:
        """
        Learn optimal decay based on historical success patterns for a file.

        Files with rapid successful changes should have shorter decay.
        Files with slow, careful changes should have longer decay.

        Returns the learned decay in minutes.
        """
        file_path = self._sanitize_file_path(file_path)

        # Get episodes for this file
        episodes = self.get_episodes(limit=100, file_path=file_path)
        if len(episodes) < 5:
            return self.default_decay_minutes  # Not enough data

        # Analyze success patterns
        successful = [e for e in episodes if e.success]
        if not successful:
            return self.default_decay_minutes * 1.5  # More cautious for risky files

        # Calculate average time between successful changes
        deltas: List[float] = []
        for i in range(len(successful) - 1):
            try:
                t1 = datetime.fromisoformat(successful[i].end_ts.replace("Z", "+00:00"))
                t2 = datetime.fromisoformat(successful[i + 1].start_ts.replace("Z", "+00:00"))
                delta = abs((t1 - t2).total_seconds() / 60)
                deltas.append(delta)
            except Exception:
                continue

        if not deltas:
            return self.default_decay_minutes

        avg_delta = sum(deltas) / len(deltas)

        # Clamp between 15 minutes and 480 minutes (8 hours)
        optimal = max(15.0, min(480.0, avg_delta / 2))

        # Store override
        old_decay = self._file_decay_overrides.get(file_path, self.default_decay_minutes)
        self._file_decay_overrides[file_path] = optimal

        # Log the adjustment
        self.record_event({
            "kind": "decay_adjustment",
            "file_path": file_path,
            "old_decay": old_decay,
            "new_decay": optimal,
        })

        return optimal

    def get_temporal_context_for_file(
        self,
        file_path: str,
        max_episodes: int = 5,
        half_life_minutes: float = 120.0,
    ) -> List[Tuple[EpisodeSummary, float]]:
        """
        Return episodes involving a file, scored by recency.
        """
        fp = self._sanitize_file_path(file_path)
        episodes = [
            e for e in self._episodes_by_id.values() if fp in e.file_paths
        ]

        now = self._now_utc()
        scored: List[Tuple[EpisodeSummary, float]] = []
        for e in episodes:
            w = self._recency_weight(e.end_ts, now=now, half_life_minutes=half_life_minutes)
            scored.append((e, w))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:max_episodes]

    # --------------- EPISODE PERSISTENCE ---------------

    def _get_last_known_event_hash(self) -> str:
        """Get the most recent event hash across all log files."""
        files = sorted(self.events_dir.glob("*.jsonl"), reverse=True)
        for f in files:
            h = self._get_last_hash_for_file(f)
            if h:
                return h
        return ""

    def _persist_episodes(self) -> None:
        """Persist episode index to disk for fast startup."""
        try:
            data = {
                "version": 1,
                "last_event_hash": self._get_last_known_event_hash(),
                "episodes": [asdict(e) for e in self._episodes_by_id.values()]
            }
            # Atomic write: write to temp file, then rename
            tmp_file = self.episodes_index_file.with_suffix(".tmp")
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            tmp_file.replace(self.episodes_index_file)
        except OSError:
            pass

    def _load_episodes_from_index(self) -> bool:
        """Load episodes from persisted index. Returns True if valid and loaded."""
        if not self.episodes_index_file.exists():
            return False
        try:
            with open(self.episodes_index_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Verify index is up-to-date
            stored_hash = data.get("last_event_hash", "")
            current_hash = self._get_last_known_event_hash()
            if stored_hash != current_hash:
                return False  # Index is stale, need full rebuild

            # Restore episodes
            for ep_data in data.get("episodes", []):
                episode = EpisodeSummary(**ep_data)
                self._episodes_by_id[episode.episode_id] = episode
                self._episodes_by_corr[episode.correlation_id] = episode
            return True
        except (OSError, json.JSONDecodeError, TypeError):
            return False

    # ============================================================
    # PUBLIC GRID QUERIES (FOR DEV_NUCLEAR / PATCHER / ORACLE)
    # ============================================================

    def find_similar_failure(
        self, error_summary: str, file_path: str
    ) -> Optional[FailurePattern]:
        """
        Fast symbolic lookup of a failure pattern before going semantic.
        """
        if not error_summary:
            return None

        file_path = self._sanitize_file_path(file_path)
        fingerprint = self._fingerprint_error(error_summary, file_path)
        if fingerprint in self._failure_patterns:
            return self._failure_patterns[fingerprint]

        # Fallback: approximate similarity on summaries
        best_fp: Optional[FailurePattern] = None
        best_score = 0.0
        for fp in self._failure_patterns.values():
            score = self._text_similarity(error_summary, fp.symbol)
            if score > best_score:
                best_score = score
                best_fp = fp

        if best_score >= 0.4:
            return best_fp
        return None

    def search_events_semantic(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Semantic search over events, if a semantic indexer is attached.
        """
        if not self.semantic_indexer:
            return []

        try:
            ids = self.semantic_indexer.search(query, top_k=top_k)
        except Exception:
            return []

        id_set = set(ids)
        results: List[Dict[str, Any]] = []

        for event in self.load_events(reverse=True):
            eid = str(event.get("id", ""))
            if eid in id_set:
                results.append(event)
                id_set.remove(eid)
                if not id_set:
                    break

        return results

    def get_failure_patterns(self) -> List[FailurePattern]:
        """Return all known failure patterns (most frequent first)."""
        return sorted(
            self._failure_patterns.values(),
            key=lambda fp: fp.occurrences,
            reverse=True,
        )

    def get_patch_outcome(self, patch_id: str) -> Optional[PatchOutcome]:
        """Get aggregated information about a patch by id."""
        return self._patch_outcomes.get(str(patch_id))

    def get_events_for_file(
        self,
        file_path: str,
        kind: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Return recent events touching a particular file (uses index if available)."""
        file_path = self._sanitize_file_path(file_path)

        # Try indexed lookup if we have an index for this file
        if file_path in self._file_event_index:
            event_ids = set(self._file_event_index[file_path])
            results: List[Dict[str, Any]] = []
            for event in self.load_events(kind=kind, limit=None, reverse=True):
                eid = str(event.get("id", ""))
                if eid in event_ids:
                    results.append(event)
                    if len(results) >= limit:
                        break
            return results

        # Fallback to full scan
        results: List[Dict[str, Any]] = []
        for event in self.load_events(kind=kind, limit=None, reverse=True):
            files = self._sanitize_files_field(event.get("files") or [])
            if file_path in files:
                results.append(event)
                if len(results) >= limit:
                    break
        return results

    def get_events_by_error_class(
        self,
        error_class: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Return events matching an error class (uses index if available)."""
        if error_class not in self._error_class_index:
            return []

        event_ids = set(self._error_class_index[error_class])
        results: List[Dict[str, Any]] = []
        for event in self.load_events(limit=None, reverse=True):
            eid = str(event.get("id", ""))
            if eid in event_ids:
                results.append(event)
                if len(results) >= limit:
                    break
        return results

    # ============================================================
    # LEGACY PATTERN / DECISION API (USED BY EXISTING TOOLS)
    # ============================================================

    def save(self) -> None:
        """
        Persist legacy memory state to disk
        (preferences/decisions/corrections/patterns).
        """
        memory_data = {
            "preferences": self.preferences,
            "updated_at": datetime.now().isoformat(),
        }
        try:
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(memory_data, f, indent=2)
        except OSError:
            pass

        decisions_data = {k: asdict(v) for k, v in self.decisions.items()}
        try:
            with open(self.decisions_file, "w", encoding="utf-8") as f:
                json.dump(decisions_data, f, indent=2)
        except OSError:
            pass

        corrections_data = [asdict(c) for c in self.corrections]
        try:
            with open(self.corrections_file, "w", encoding="utf-8") as f:
                json.dump(corrections_data, f, indent=2)
        except OSError:
            pass

        for pattern in self.patterns.values():
            pattern_file = self.patterns_dir / f"{pattern.pattern_id}.json"
            try:
                with open(pattern_file, "w", encoding="utf-8") as f:
                    json.dump(asdict(pattern), f, indent=2)
            except OSError:
                continue

    # Corrections → Patterns

    def record_correction(
        self, file_path: str, ai_code: str, human_code: str, context: str
    ) -> str:
        """Record a correction and maybe promote to a reusable pattern."""
        correction_id = hashlib.md5(
            f"{file_path}{ai_code}{human_code}{datetime.now()}".encode("utf-8")
        ).hexdigest()[:12]

        correction = Correction(
            correction_id=correction_id,
            file_path=self._sanitize_file_path(file_path),
            ai_code=ai_code,
            human_code=human_code,
            context=context,
            timestamp=datetime.now().isoformat(),
            applied=True,
        )

        self.corrections.append(correction)

        similar = self._find_similar_corrections(correction)
        if len(similar) >= 2:
            self._promote_to_pattern(similar)

        self.save()
        return correction_id

    def _find_similar_corrections(self, correction: Correction) -> List[Correction]:
        """Very simple similarity over AI-side code."""
        similar: List[Correction] = []
        for c in self.corrections:
            if c.file_path == correction.file_path:
                similarity = self._compute_similarity(c.ai_code, correction.ai_code)
                if similarity > 0.7:
                    similar.append(c)
        return similar

    @staticmethod
    def _compute_similarity(text1: str, text2: str) -> float:
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union)

    def _promote_to_pattern(self, corrections: List[Correction]) -> None:
        """Turn repeated corrections into a reusable pattern."""
        if not corrections:
            return

        first = corrections[0]
        key = f"{first.context}{first.human_code}"
        pattern_id = hashlib.md5(key.encode("utf-8")).hexdigest()[:12]

        if pattern_id in self.patterns:
            pat = self.patterns[pattern_id]
            pat.frequency += len(corrections)
            pat.confidence = min(0.99, pat.confidence + 0.1 * len(corrections))
            pat.last_used = datetime.now().isoformat()
        else:
            pattern = CodePattern(
                pattern_id=pattern_id,
                name=f"Pattern from {first.file_path}",
                context=first.context,
                ai_version=first.ai_code,
                human_version=first.human_code,
                frequency=len(corrections),
                confidence=min(0.9, 0.5 + len(corrections) * 0.1),
                created_at=datetime.now().isoformat(),
                last_used=datetime.now().isoformat(),
                tags=[Path(first.file_path).suffix[1:] or "code"],
            )
            self.patterns[pattern_id] = pattern

        self.save()

    # Decisions / Preferences

    def add_decision(
        self,
        title: str,
        decision: str,
        reason: str,
        examples: List[str],
        tags: List[str],
        created_by: str = "user",
    ) -> str:
        decision_id = hashlib.md5(
            f"{title}{decision}{datetime.now()}".encode("utf-8")
        ).hexdigest()[:12]

        arch_decision = ArchitecturalDecision(
            decision_id=decision_id,
            title=title,
            decision=decision,
            reason=reason,
            examples=examples,
            created_at=datetime.now().isoformat(),
            created_by=created_by,
            tags=tags,
        )

        self.decisions[decision_id] = arch_decision
        self.save()
        return decision_id

    def set_preference(self, key: str, value: Any) -> None:
        self.preferences[key] = value
        self.save()

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self.preferences.get(key, default)

    # Query / Application

    def get_relevant_patterns(
        self, code: str, threshold: float = 0.5
    ) -> List[CodePattern]:
        relevant: List[CodePattern] = []
        for pattern in self.patterns.values():
            if pattern.confidence >= threshold and pattern.matches(code):
                relevant.append(pattern)

        return sorted(relevant, key=lambda p: p.confidence, reverse=True)

    def get_relevant_decisions(self, tags: List[str]) -> List[ArchitecturalDecision]:
        relevant: List[ArchitecturalDecision] = []
        for decision in self.decisions.values():
            if any(tag in decision.tags for tag in tags):
                relevant.append(decision)
        return relevant

    def apply_patterns(self, code: str) -> str:
        """
        Apply high-confidence patterns to a block of code.
        Used on generated code, NOT on patch metadata.
        """
        patterns = self.get_relevant_patterns(code)

        modified_code = code
        for pattern in patterns:
            if pattern.ai_version in modified_code:
                modified_code = modified_code.replace(
                    pattern.ai_version, pattern.human_version
                )
                pattern.last_used = datetime.now().isoformat()
                pattern.frequency += 1

        if patterns:
            self.save()

        return modified_code

    def get_context_for_llm(self) -> str:
        """
        Build a short, text-only context section describing decisions,
        preferences, top patterns, and high-level failure patterns.
        """
        parts: List[str] = []

        if self.preferences:
            parts.append("PROJECT PREFERENCES:")
            for key, value in self.preferences.items():
                parts.append(f"  {key}: {value}")
            parts.append("")

        if self.decisions:
            parts.append("ARCHITECTURAL DECISIONS:")
            for decision in list(self.decisions.values())[:5]:
                parts.append(f"  - {decision.title}")
                parts.append(f"    Decision: {decision.decision}")
                parts.append(f"    Reason: {decision.reason}")
            parts.append("")

        high_conf_patterns = [
            p for p in self.patterns.values() if p.confidence >= 0.7
        ]
        if high_conf_patterns:
            parts.append("LEARNED PATTERNS:")
            for pattern in high_conf_patterns[:5]:
                parts.append(
                    f"  - {pattern.name} (confidence: {pattern.confidence:.2f})"
                )
                parts.append(f"    Context: {pattern.context}")
                snippet = pattern.human_version.strip().splitlines()
                if snippet:
                    parts.append(f"    Example: {snippet[0][:120]}")
            parts.append("")

        if self._failure_patterns:
            parts.append("FAILURE PATTERNS:")
            top_failures = sorted(
                self._failure_patterns.values(),
                key=lambda fp: fp.occurrences,
                reverse=True,
            )[:5]
            for fp in top_failures:
                parts.append(
                    f"  - {fp.error_class} at {fp.symbol} "
                    f"(file: {fp.file_path}, occurrences: {fp.occurrences})"
                )
            parts.append("")

        return "\n".join(parts) if parts else "No project memory recorded yet."

    def get_stats(self) -> Dict[str, int]:
        """
        Summary statistics for CLI / DevAgent.
        """
        high_conf = sum(1 for p in self.patterns.values() if p.confidence >= 0.7)

        total_events = 0
        for _ in self.load_events(limit=None, reverse=False):
            total_events += 1

        return {
            "patterns": len(self.patterns),
            "high_confidence_patterns": high_conf,
            "decisions": len(self.decisions),
            "corrections": len(self.corrections),
            "preferences": len(self.preferences),
            "events": total_events,
            "failure_patterns": len(self._failure_patterns),
            "patch_outcomes": len(self._patch_outcomes),
            "episodes": len(self._episodes_by_id),
        }

    # ------------------------------------------------------------
    # PATCH LOGGING (Used by ForgeAgent and MemoryGrid)
    # ------------------------------------------------------------

    def log_patch_success(
        self,
        task: str,
        patches: Dict[str, str],
        oracle: Optional[Dict] = None,
        temporal: Optional[int] = None,
    ) -> str:
        """
        Log a successful patch application.

        Args:
            task: The task description that generated the patch
            patches: Dict of {file_path: new_content}
            oracle: Optional oracle impact data
            temporal: Optional temporal score

        Returns:
            Event ID
        """
        event = {
            "kind": "patch_success",
            "status": "applied",
            "agent": "forge",
            "task": task,
            "files": list(patches.keys()),
            "patch_id": self._generate_patch_id(task, patches),
            "oracle_impact": oracle,
            "temporal_score": temporal,
        }
        return self.record_event(event)

    def log_patch_failure(
        self,
        task: str,
        patches: Dict[str, str],
        errors: List[str] = None,
        warnings: List[str] = None,
        output: str = "",
    ) -> str:
        """
        Log a failed patch attempt.

        Args:
            task: The task description that generated the patch
            patches: Dict of {file_path: new_content}
            errors: List of error messages
            warnings: List of warning messages
            output: Raw test/simulation output

        Returns:
            Event ID
        """
        event = {
            "kind": "patch_attempt",
            "status": "sim_failed",
            "agent": "forge",
            "task": task,
            "files": list(patches.keys()),
            "patch_id": self._generate_patch_id(task, patches),
            "error_summary": "; ".join(errors[:3]) if errors else "",
            "error_details": output[:500] if output else "",
            "tags": ["failure", "simulation"],
        }
        return self.record_event(event)

    def _generate_patch_id(self, task: str, patches: Dict[str, str]) -> str:
        """Generate a unique patch ID."""
        import hashlib
        content = f"{task}:{','.join(sorted(patches.keys()))}"
        return hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]

    # ------------------------------------------------------------
    # DECISION QUERIES (Used by ForgeAgent and MemoryGrid)
    # ------------------------------------------------------------

    def latest_decisions(self, limit: int = 10) -> List[str]:
        """
        Get the most recent architectural decisions as formatted strings.

        Args:
            limit: Maximum number of decisions to return

        Returns:
            List of decision summaries
        """
        if not self.decisions:
            return []

        # Sort by created_at descending
        sorted_decisions = sorted(
            self.decisions.values(),
            key=lambda d: d.created_at,
            reverse=True,
        )

        result = []
        for d in sorted_decisions[:limit]:
            summary = f"[{d.title}] {d.decision}"
            if d.reason:
                summary += f" (Reason: {d.reason})"
            result.append(summary)

        return result

    def log_event(
        self,
        kind: str,
        payload: dict,
        source: str = "memory",
    ) -> str:
        """
        Convenience method for logging generic events.

        Args:
            kind: Event type
            payload: Event data
            source: Source identifier

        Returns:
            Event ID
        """
        event = {
            "kind": kind,
            "source": source,
            **payload,
        }
        return self.record_event(event)

    # ------------------------------------------------------------
    # SMALL UTILS
    # ------------------------------------------------------------

    @staticmethod
    def _text_similarity(a: str, b: str) -> float:
        """
        Enhanced similarity using Jaccard + character n-grams for fuzzy matching.
        """
        if not a or not b:
            return 0.0

        a_lower = a.lower()
        b_lower = b.lower()

        # Word-level Jaccard
        a_words = {w for w in a_lower.split() if w}
        b_words = {w for w in b_lower.split() if w}

        if not a_words or not b_words:
            return 0.0

        word_inter = a_words & b_words
        word_union = a_words | b_words
        jaccard = len(word_inter) / len(word_union)

        # Character 3-gram similarity for fuzzy matching
        def ngrams(text: str, n: int = 3) -> set:
            return {text[i:i + n] for i in range(len(text) - n + 1)}

        a_ngrams = ngrams(a_lower)
        b_ngrams = ngrams(b_lower)

        if a_ngrams and b_ngrams:
            ngram_inter = a_ngrams & b_ngrams
            ngram_union = a_ngrams | b_ngrams
            ngram_sim = len(ngram_inter) / len(ngram_union)
        else:
            ngram_sim = 0.0

        # Weighted combination: 60% word Jaccard, 40% n-gram
        return 0.6 * jaccard + 0.4 * ngram_sim
