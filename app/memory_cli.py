#!/usr/bin/env python3
"""
memory_cli.py - Memory Operations Console (MOC) for SOVR

Hybrid CLI interface for the research-grade ProjectMemory system.

Features:
    - Init + stats
    - Event log browsing
    - Failure pattern exploration
    - Patch lifecycle introspection
    - Temporal episodes & recency
    - Semantic search (if indexer attached)
    - Hot files / error hotspots
    - Integrity verification + repair
    - Legacy patterns/decisions/preferences API

Output style:
    - Adaptive: detects TTY + color support
    - Flags:
        --no-color   → force plain
        --rich       → prefer richer styling
        --plain      → minimal
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from project_memory import ProjectMemory, EpisodeSummary, FailurePattern, PatchOutcome


# ================================================================
# OUTPUT STYLE / RENDERING
# ================================================================


class Printer:
    """
    Adaptive output helper.

    Modes:
        - plain: minimal, ASCII-safe
        - rich:  uses ANSI color if available
    """

    def __init__(self, args: argparse.Namespace) -> None:
        self.force_plain = getattr(args, "plain", False)
        self.force_rich = getattr(args, "rich", False)
        self.no_color = getattr(args, "no_color", False)

        self.is_tty = sys.stdout.isatty()
        self.supports_color = self.is_tty and not self.no_color

        if self.force_plain:
            self.mode = "plain"
        elif self.force_rich and self.supports_color:
            self.mode = "rich"
        elif self.supports_color:
            self.mode = "rich"
        else:
            self.mode = "plain"

    # ---- color helpers ----

    def _c(self, text: str, code: str) -> str:
        if self.mode != "rich":
            return text
        return f"\033[{code}m{text}\033[0m"

    def bold(self, text: str) -> str:
        return self._c(text, "1")

    def dim(self, text: str) -> str:
        return self._c(text, "2")

    def green(self, text: str) -> str:
        return self._c(text, "32")

    def red(self, text: str) -> str:
        return self._c(text, "31")

    def yellow(self, text: str) -> str:
        return self._c(text, "33")

    def cyan(self, text: str) -> str:
        return self._c(text, "36")

    # ---- section helpers ----

    def h1(self, title: str) -> None:
        print()
        print(self.bold(title))
        print(self.bold("-" * len(title)))

    def h2(self, title: str) -> None:
        print()
        print(self.bold(title))
        print(self.dim("-" * len(title)))

    def bullet(self, text: str, indent: int = 2) -> None:
        print(" " * indent + "• " + text)

    def kv(self, key: str, value: Any, pad: int = 16) -> None:
        label = (key + ":").ljust(pad)
        print(f"{self.bold(label)} {value}")

    def json_block(self, data: Any) -> None:
        print(json.dumps(data, indent=2, ensure_ascii=False))


# ================================================================
# HELPERS
# ================================================================


def _get_memory(args: argparse.Namespace) -> ProjectMemory:
    # In future you might want to allow --root
    return ProjectMemory(project_root=".")


def _shorten(text: str, limit: int = 80) -> str:
    text = str(text)
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def _iter_events_for_file(
    memory: ProjectMemory, file_path: str, kind: Optional[str] = None, limit: int = 50
) -> Iterable[Dict[str, Any]]:
    return memory.get_events_for_file(file_path=file_path, kind=kind, limit=limit)


# ================================================================
# COMMAND IMPLEMENTATIONS
# ================================================================


def cmd_init(args: argparse.Namespace) -> None:
    _ = _get_memory(args)  # instantiation ensures .devforge exists
    p = Printer(args)
    p.h1("Project Memory Initialized")
    print("✓ Project memory initialized at .devforge/")


def cmd_stats(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)
    stats = memory.get_stats()

    p.h1("Project Memory Statistics")
    p.kv("Patterns", stats.get("patterns", 0))
    p.kv("High-confidence patterns", stats.get("high_confidence_patterns", 0))
    p.kv("Decisions", stats.get("decisions", 0))
    p.kv("Corrections", stats.get("corrections", 0))
    p.kv("Preferences", stats.get("preferences", 0))
    p.kv("Events", stats.get("events", 0))
    p.kv("Failure patterns", stats.get("failure_patterns", 0))
    p.kv("Patch outcomes", stats.get("patch_outcomes", 0))
    p.kv("Episodes", stats.get("episodes", 0))

    if getattr(args, "deep", False):
        p.h2("Hints")
        p.bullet("Use `memory failures` to inspect recurrent error signatures.")
        p.bullet("Use `memory episodes` to view temporal flows.")
        p.bullet("Use `memory hot-files` to see fragile modules.")


def cmd_log(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    limit = args.limit
    kind = args.kind
    file_filter = args.file

    p.h1("Event Log")

    count = 0
    for event in memory.load_events(kind=kind, limit=None, reverse=True):
        if file_filter:
            files = event.get("files") or []
            if not isinstance(files, list):
                files = [files]
            if file_filter not in files:
                continue

        ts = event.get("ts", "?")
        eid = event.get("id", "?")
        ekind = event.get("kind", "?")
        status = event.get("status", "")
        summary = _shorten(event.get("error_summary", "") or event.get("summary", ""))

        line = f"[{ts}] {p.cyan(ekind)}"
        if status:
            line += f" {p.dim('(' + status + ')')}"
        line += f"  id={eid}"
        print(line)
        if summary:
            print("   " + p.dim(summary))

        count += 1
        if limit is not None and count >= limit:
            break

    if count == 0:
        print("(no events)")


def cmd_failures(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    file_path = args.file
    error_class = args.error_class

    patterns: List[FailurePattern] = memory.get_failure_patterns()

    if file_path:
        patterns = [fp for fp in patterns if fp.file_path == file_path]
    if error_class:
        patterns = [fp for fp in patterns if fp.error_class == error_class]

    p.h1("Failure Patterns")

    if not patterns:
        print("  (none yet)")
        return

    for fp in patterns:
        p.h2(fp.pattern_id)
        p.kv("Error class", fp.error_class)
        p.kv("Symbol", fp.symbol)
        p.kv("File", fp.file_path)
        p.kv("Occurrences", fp.occurrences)
        p.kv("Last seen", fp.last_seen)
        if fp.tags:
            p.kv("Tags", ", ".join(fp.tags))


def cmd_failure_detail(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    pattern_id = args.pattern_id
    patterns: List[FailurePattern] = memory.get_failure_patterns()
    target = next((fp for fp in patterns if fp.pattern_id == pattern_id), None)

    if not target:
        print(f"No failure pattern found with id: {pattern_id}")
        return

    p.h1(f"Failure Pattern {pattern_id}")
    p.kv("Error class", target.error_class)
    p.kv("Symbol", target.symbol)
    p.kv("File", target.file_path)
    p.kv("Occurrences", target.occurrences)
    p.kv("Last seen", target.last_seen)
    if target.tags:
        p.kv("Tags", ", ".join(target.tags))

    p.h2("Recent Events")
    # Show a few events matching the fingerprint via file + error_summary
    shown = 0
    for event in memory.load_events(kind=None, limit=None, reverse=True):
        summary = str(event.get("error_summary", "")).strip()
        fp = memory._fingerprint_error(summary, target.file_path)  # type: ignore[attr-defined]
        if fp == target.fingerprint:
            ts = event.get("ts", "?")
            eid = event.get("id", "?")
            status = event.get("status", "")
            print(f"- [{ts}] id={eid} status={status}")
            print("   " + _shorten(summary))
            shown += 1
            if shown >= 10:
                break
    if shown == 0:
        print("  (no matching events found in recent logs)")


def cmd_patch(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)
    patch_id = args.patch_id

    outcome: Optional[PatchOutcome] = memory.get_patch_outcome(patch_id)
    if not outcome:
        print(f"No patch outcome found for patch_id={patch_id}")
        return

    p.h1(f"Patch {patch_id}")
    p.kv("Status", outcome.status)
    p.kv("Attempts", outcome.attempts)
    p.kv("Agent", outcome.agent)
    p.kv("Files", ", ".join(outcome.files) or "(none)")
    p.kv("Error fingerprint", outcome.error_fingerprint or "(none)")

    p.h2("Event Timeline")
    for event in memory.load_events(limit=None, reverse=False):
        if str(event.get("patch_id", "")) != patch_id:
            continue
        ts = event.get("ts", "?")
        kind = event.get("kind", "?")
        status = event.get("status", "")
        summary = _shorten(event.get("error_summary", "") or event.get("summary", ""))
        print(f"- [{ts}] {kind} ({status})")
        if summary:
            print("   " + p.dim(summary))


def cmd_patch_history(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)
    file_path = args.file

    p.h1(f"Patch History for {file_path}")

    seen = set()
    for event in _iter_events_for_file(memory, file_path=file_path, kind=None, limit=200):
        patch_id = event.get("patch_id")
        if not patch_id or patch_id in seen:
            continue
        seen.add(patch_id)
        status = event.get("status", "")
        ts = event.get("ts", "?")
        print(f"- patch_id={patch_id}  [{ts}]  status={status}")

    if not seen:
        print("  (no patch events touching this file)")


def cmd_patch_chain(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)
    corr_id = args.correlation_id

    p.h1(f"Patch Chain for correlation_id={corr_id}")

    count = 0
    for event in memory.load_events(limit=None, reverse=False):
        if str(event.get("correlation_id", "")) != corr_id:
            continue
        ts = event.get("ts", "?")
        kind = event.get("kind", "?")
        status = event.get("status", "")
        patch_id = event.get("patch_id", "")
        summary = _shorten(event.get("error_summary", "") or event.get("summary", ""))
        line = f"- [{ts}] {kind}"
        if patch_id:
            line += f" patch_id={patch_id}"
        if status:
            line += f" ({status})"
        print(line)
        if summary:
            print("   " + p.dim(summary))
        count += 1

    if count == 0:
        print("  (no events for this correlation_id)")


def cmd_episodes(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    episodes = memory.get_episodes(limit=args.limit)

    p.h1("Episodes")
    if not episodes:
        print("  (none yet)")
        return

    for e in episodes:
        status = p.green("SUCCESS") if e.success else p.red("FAILURE")
        print(f"- {p.bold(e.episode_id)}  [{e.start_ts} → {e.end_ts}]  {status}")
        print(
            f"   corr={e.correlation_id}  patch={e.patch_id or '-'}"
            f"  failures={e.failure_count}  events={len(e.event_ids)}"
        )
        print("   files: " + _shorten(", ".join(e.file_paths), 100))


def cmd_episode_detail(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    eid = args.episode_id
    e = memory.get_episode_by_id(eid)
    if not e:
        print(f"No episode found with id={eid}")
        return

    p.h1(f"Episode {e.episode_id}")
    p.kv("Correlation id", e.correlation_id)
    p.kv("Patch id", e.patch_id or "(none)")
    p.kv("Agent", e.agent or "(unknown)")
    p.kv("Start", e.start_ts)
    p.kv("End", e.end_ts)
    p.kv("Duration (s)", f"{e.duration_seconds:.2f}")
    p.kv("Events", len(e.event_ids))
    p.kv("Failures", e.failure_count)
    p.kv("Success", e.success)

    p.h2("Kinds")
    for kind, count in e.kinds.items():
        print(f"  - {kind}: {count}")

    if e.file_paths:
        p.h2("Files")
        for f in e.file_paths:
            p.bullet(f)


def cmd_timeline(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)
    file_path = args.file

    p.h1(f"Episodes involving {file_path}")

    episodes = memory.get_episodes(limit=200, file_path=file_path)
    if not episodes:
        print("  (no episodes for this file)")
        return

    for e in episodes:
        status = p.green("SUCCESS") if e.success else p.red("FAILURE")
        print(f"- {p.bold(e.episode_id)} [{e.start_ts} → {e.end_ts}] {status}")
        print(
            f"   corr={e.correlation_id}  patch={e.patch_id or '-'}"
            f"  failures={e.failure_count}  events={len(e.event_ids)}"
        )


def cmd_recent(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    episodes = memory.get_episodes(limit=args.limit)
    p.h1(f"Recent {len(episodes)} Episodes")
    if not episodes:
        print("  (none yet)")
        return

    for e in episodes:
        status = p.green("OK") if e.success else p.red("FAIL")
        print(f"- [{e.end_ts}] {status}  episode_id={e.episode_id} corr={e.correlation_id}")


def cmd_search(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)
    query = args.query

    p.h1(f"Semantic Search: {query!r}")

    events = memory.search_events_semantic(query=query, top_k=args.limit)
    if not events:
        print("  (no semantic results or no semantic indexer attached)")
        return

    for event in events:
        ts = event.get("ts", "?")
        kind = event.get("kind", "?")
        status = event.get("status", "")
        eid = event.get("id", "?")
        summary = _shorten(event.get("error_summary", "") or event.get("summary", ""))
        print(f"- [{ts}] {kind} ({status}) id={eid}")
        if summary:
            print("   " + p.dim(summary))


def cmd_hot_files(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    # naive frequency-based fragility measure from failure_patterns
    patterns = memory.get_failure_patterns()
    counts: Dict[str, int] = {}
    for fp in patterns:
        counts[fp.file_path] = counts.get(fp.file_path, 0) + fp.occurrences

    p.h1("Hot Files (by failure frequency)")
    if not counts:
        print("  (no failure patterns yet)")
        return

    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[: args.limit]
    for path, freq in ranked:
        print(f"- {path}  ({freq} failures)")


def cmd_hot_errors(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    patterns = memory.get_failure_patterns()
    counts: Dict[str, int] = {}
    for fp in patterns:
        key = f"{fp.error_class}:{fp.symbol}"
        counts[key] = counts.get(key, 0) + fp.occurrences

    p.h1("Hot Errors (by frequency)")
    if not counts:
        print("  (no failure patterns yet)")
        return

    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[: args.limit]
    for key, freq in ranked:
        print(f"- {key}  ({freq} occurrences)")


def _verify_log_file(path: Path) -> Tuple[int, int]:
    """
    Verify hash chain integrity for a single log file.

    Returns: (total_events, broken_events)
    """
    total = 0
    broken = 0
    prev_hash = ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    broken += 1
                    continue
                total += 1
                stored_hash = str(ev.get("hash", ""))
                stored_prev = str(ev.get("prev_hash", ""))

                # Check chain continuity
                if stored_prev != prev_hash:
                    broken += 1

                # Recompute expected hash (excluding 'hash' field)
                cloned = dict(ev)
                cloned.pop("hash", None)
                payload = json.dumps(cloned, sort_keys=True, ensure_ascii=False)
                recomputed = ProjectMemory._compute_event_hash(  # type: ignore[attr-defined]
                    None, cloned, prev_hash  # type: ignore[arg-type]
                )
                # Actually, _compute_event_hash is an instance method; fall back:
                from hashlib import sha256  # local import to avoid confusion
                recomputed = sha256(f"{prev_hash}|{payload}".encode("utf-8")).hexdigest()

                if stored_hash != recomputed:
                    broken += 1

                prev_hash = stored_hash
    except OSError:
        # treat unreadable file as fully broken
        return 0, 1
    return total, broken


def cmd_verify(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    p.h1("Verifying Event Log Integrity")

    events_dir: Path = memory.events_dir  # type: ignore[attr-defined]
    files = sorted(events_dir.glob("*.jsonl"))
    if not files:
        print("  (no event log files)")
        return

    total_events = 0
    total_broken = 0
    for path in files:
        t, b = _verify_log_file(path)
        total_events += t
        total_broken += b
        status = p.green("OK") if b == 0 else p.red("BROKEN")
        print(f"- {path.name}: {status}  (events={t}, anomalies={b})")

    p.h2("Summary")
    p.kv("Total events", total_events)
    p.kv("Total anomalies", total_broken)
    if total_broken == 0:
        print(p.green("All hash chains appear consistent."))
    else:
        print(
            p.red(
                "Some anomalies detected. Consider running `memory repair` "
                "or inspecting logs manually."
            )
        )


def cmd_repair(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    p.h1("Repairing Event Log Hash Chains")
    events_dir: Path = memory.events_dir  # type: ignore[attr-defined]
    files = sorted(events_dir.glob("*.jsonl"))
    if not files:
        print("  (no event log files)")
        return

    for path in files:
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw_lines = [ln.strip() for ln in f if ln.strip()]
        except OSError:
            print(p.red(f"- {path.name}: unreadable, skipped"))
            continue

        events: List[Dict[str, Any]] = []
        for line in raw_lines:
            try:
                ev = json.loads(line)
                events.append(ev)
            except json.JSONDecodeError:
                # skip corrupted event
                continue

        # Rebuild chain
        prev_hash = ""
        fixed_lines: List[str] = []
        from hashlib import sha256

        for ev in events:
            ev["prev_hash"] = prev_hash
            cloned = dict(ev)
            cloned.pop("hash", None)
            payload = json.dumps(cloned, sort_keys=True, ensure_ascii=False)
            h = sha256(f"{prev_hash}|{payload}".encode("utf-8")).hexdigest()
            ev["hash"] = h
            prev_hash = h
            fixed_lines.append(json.dumps(ev, ensure_ascii=False))

        try:
            with open(path, "w", encoding="utf-8") as f:
                for ln in fixed_lines:
                    f.write(ln + "\n")
            print(f"- {path.name}: repaired ({len(events)} events)")
        except OSError:
            print(p.red(f"- {path.name}: failed to rewrite"))

    print(p.green("Repair pass completed."))


def cmd_patterns(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    p.h1("Learned Patterns")
    if not memory.patterns:
        print("  (none yet)")
        return

    for pattern in memory.patterns.values():
        p.h2(pattern.name)
        p.kv("ID", pattern.pattern_id)
        p.kv("Confidence", f"{pattern.confidence:.2%}")
        p.kv("Frequency", pattern.frequency)
        p.kv("Context", pattern.context)
        if pattern.tags:
            p.kv("Tags", ", ".join(pattern.tags))


def cmd_decisions(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    p.h1("Architectural Decisions")
    if not memory.decisions:
        print("  (none yet)")
        return

    for decision in memory.decisions.values():
        p.h2(decision.title)
        p.kv("ID", decision.decision_id)
        p.kv("Decision", decision.decision)
        p.kv("Reason", decision.reason)
        p.kv("Created", decision.created_at)
        if decision.tags:
            p.kv("Tags", ", ".join(decision.tags))


def cmd_add_decision(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    p = Printer(args)

    title = input("Title: ").strip()
    decision = input("Decision: ").strip()
    reason = input("Reason: ").strip()
    examples_str = input("Examples (comma-separated): ").strip()
    tags_str = input("Tags (comma-separated): ").strip()

    examples = [e.strip() for e in examples_str.split(",") if e.strip()] if examples_str else []
    tags = [t.strip() for t in tags_str.split(",") if t.strip()]

    decision_id = memory.add_decision(
        title=title,
        decision=decision,
        reason=reason,
        examples=examples,
        tags=tags,
    )
    print(f"\n✓ Added decision: {decision_id}")


def cmd_set_pref(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    key = args.key
    raw_value = args.value

    # Use ast.literal_eval for safe parsing of Python literals
    # This only allows: strings, bytes, numbers, tuples, lists, dicts, sets, booleans, None
    import ast
    try:
        value = ast.literal_eval(raw_value)
    except (ValueError, SyntaxError):
        # If it's not a valid Python literal, treat it as a string
        value = raw_value

    memory.set_preference(key, value)
    print(f"✓ Set {key} = {value!r}")


def cmd_get_pref(args: argparse.Namespace) -> None:
    memory = _get_memory(args)
    key = args.key
    value = memory.get_preference(key)
    print(f"{key} = {value!r}")


def cmd_context(args: argparse.Namespace) -> None:
    """
    Context builder for LLMs.

    Variants:
        - bare `context` → legacy text block
        - --file         → include temporal/failure context for file
        - --patch        → patch-centric context
        - --episode      → episode-centric context
    """
    memory = _get_memory(args)
    p = Printer(args)

    file_path = args.file
    patch_id = args.patch_id
    episode_id = args.episode_id

    if not any([file_path, patch_id, episode_id]):
        # legacy behavior
        p.h1("LLM Context (Legacy)")
        print(memory.get_context_for_llm())
        return

    p.h1("LLM Context (Rich)")

    # Base legacy context
    print(p.bold("=== PROJECT CONTEXT ==="))
    print(memory.get_context_for_llm())
    print()

    if file_path:
        print(p.bold("=== FILE TEMPORAL CONTEXT ==="))
        episodes = memory.get_temporal_context_for_file(file_path, max_episodes=5)
        if not episodes:
            print("  (no episodes yet for this file)")
        else:
            for ep, weight in episodes:
                status = "OK" if ep.success else "FAIL"
                print(
                    f"- episode_id={ep.episode_id}  "
                    f"corr={ep.correlation_id}  patch={ep.patch_id or '-'}"
                )
                print(
                    f"   weight={weight:.3f}  failures={ep.failure_count}  "
                    f"events={len(ep.event_ids)}  [{ep.start_ts} → {ep.end_ts}]"
                )
        print()

    if patch_id:
        print(p.bold("=== PATCH CONTEXT ==="))
        outcome = memory.get_patch_outcome(patch_id)
        if not outcome:
            print(f"  (no patch outcome for id={patch_id})")
        else:
            p.kv("Status", outcome.status)
            p.kv("Attempts", outcome.attempts)
            p.kv("Agent", outcome.agent)
            p.kv("Files", ", ".join(outcome.files) or "(none)")
            print()

    if episode_id:
        print(p.bold("=== EPISODE CONTEXT ==="))
        e = memory.get_episode_by_id(episode_id)
        if not e:
            print(f"  (no episode with id={episode_id})")
        else:
            p.kv("Correlation id", e.correlation_id)
            p.kv("Patch id", e.patch_id or "(none)")
            p.kv("Agent", e.agent or "(unknown)")
            p.kv("Duration (s)", f"{e.duration_seconds:.2f}")
            p.kv("Failures", e.failure_count)
            p.kv("Events", len(e.event_ids))
            print("Files:")
            for f in e.file_paths:
                p.bullet(f)
        print()


def cmd_semantic_stats(args: argparse.Namespace) -> None:
    """Show semantic index statistics."""
    memory = _get_memory(args)
    p = Printer(args)

    p.h1("Semantic Index Statistics")

    if not memory.semantic_indexer:
        print("  (no semantic indexer attached)")
        return

    indexer = memory.semantic_indexer
    if hasattr(indexer, 'get_stats'):
        stats = indexer.get_stats()
        p.kv("Documents indexed", stats.get("documents", 0))
        p.kv("Vocabulary size", stats.get("vocabulary_size", 0))
        p.kv("Total indexed", stats.get("total_indexed", 0))
    else:
        doc_count = len(getattr(indexer, 'documents', {}))
        vocab_size = len(getattr(indexer, '_doc_freq', {}))
        p.kv("Documents indexed", doc_count)
        p.kv("Vocabulary size", vocab_size)


def cmd_decay(args: argparse.Namespace) -> None:
    """Show/set file decay settings."""
    memory = _get_memory(args)
    p = Printer(args)

    file_path = args.file
    learn = getattr(args, 'learn', False)
    set_value = getattr(args, 'set', None)

    if learn and file_path:
        optimal = memory.learn_optimal_decay(file_path)
        print(f"Learned optimal decay for {file_path}: {optimal:.1f} minutes")
        return

    if set_value is not None and file_path:
        memory._file_decay_overrides[file_path] = set_value
        print(f"Set decay for {file_path}: {set_value:.1f} minutes")
        return

    p.h1("Temporal Decay Settings")
    p.kv("Default decay", f"{memory.default_decay_minutes:.1f} minutes")

    if memory._file_decay_overrides:
        p.h2("File-specific overrides")
        for path, decay in memory._file_decay_overrides.items():
            print(f"  {path}: {decay:.1f} minutes")
    else:
        print("  (no file-specific overrides)")


# ================================================================
# ARGPARSE WIRES
# ================================================================


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memory",
        description="SOVR ProjectMemory Operations Console",
    )
    parser.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    parser.add_argument("--rich", action="store_true", help="Prefer richer output")
    parser.add_argument("--plain", action="store_true", help="Force plain output")

    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize project memory")
    p_init.set_defaults(func=cmd_init)

    # stats
    p_stats = sub.add_parser("stats", help="Show memory statistics")
    p_stats.add_argument("--deep", action="store_true", help="Show extended hints")
    p_stats.set_defaults(func=cmd_stats)

    # log
    p_log = sub.add_parser("log", help="Browse event log")
    p_log.add_argument("-n", "--limit", type=int, default=25, help="Max events to show")
    p_log.add_argument("-k", "--kind", type=str, help="Filter by event kind")
    p_log.add_argument("-f", "--file", type=str, help="Filter by file path")
    p_log.set_defaults(func=cmd_log)

    # failures
    p_failures = sub.add_parser("failures", help="List failure patterns")
    p_failures.add_argument("-f", "--file", type=str, help="Filter by file path")
    p_failures.add_argument(
        "-c", "--error-class", type=str, help="Filter by error class"
    )
    p_failures.set_defaults(func=cmd_failures)

    # failure detail
    p_failure = sub.add_parser("failure", help="Show a specific failure pattern")
    p_failure.add_argument("pattern_id", type=str, help="Failure pattern id")
    p_failure.set_defaults(func=cmd_failure_detail)

    # patch
    p_patch = sub.add_parser("patch", help="Show patch lifecycle")
    p_patch.add_argument("patch_id", type=str, help="Patch id")
    p_patch.set_defaults(func=cmd_patch)

    # patch-history
    p_ph = sub.add_parser("patch-history", help="Show patch history for a file")
    p_ph.add_argument("-f", "--file", type=str, required=True, help="File path")
    p_ph.set_defaults(func=cmd_patch_history)

    # patch-chain
    p_pc = sub.add_parser("patch-chain", help="Show patch chain for correlation_id")
    p_pc.add_argument("correlation_id", type=str, help="Correlation id")
    p_pc.set_defaults(func=cmd_patch_chain)

    # episodes
    p_eps = sub.add_parser("episodes", help="List episodes")
    p_eps.add_argument(
        "-n", "--limit", type=int, default=25, help="Max episodes to show"
    )
    p_eps.set_defaults(func=cmd_episodes)

    # episode detail
    p_ep = sub.add_parser("episode", help="Show a specific episode")
    p_ep.add_argument("episode_id", type=str, help="Episode id")
    p_ep.set_defaults(func=cmd_episode_detail)

    # timeline
    p_tl = sub.add_parser("timeline", help="Show episodes for a file")
    p_tl.add_argument("-f", "--file", type=str, required=True, help="File path")
    p_tl.set_defaults(func=cmd_timeline)

    # recent
    p_recent = sub.add_parser("recent", help="Show recent episodes")
    p_recent.add_argument(
        "-n", "--limit", type=int, default=15, help="Max episodes to show"
    )
    p_recent.set_defaults(func=cmd_recent)

    # search
    p_search = sub.add_parser("search", help="Semantic search over events")
    p_search.add_argument("query", type=str, help="Query string")
    p_search.add_argument(
        "-n", "--limit", type=int, default=5, help="Max results to show"
    )
    p_search.set_defaults(func=cmd_search)

    # hot-files
    p_hf = sub.add_parser("hot-files", help="List fragile/high-failure files")
    p_hf.add_argument(
        "-n", "--limit", type=int, default=20, help="Max files to show"
    )
    p_hf.set_defaults(func=cmd_hot_files)

    # hot-errors
    p_he = sub.add_parser("hot-errors", help="List most frequent errors")
    p_he.add_argument(
        "-n", "--limit", type=int, default=20, help="Max errors to show"
    )
    p_he.set_defaults(func=cmd_hot_errors)

    # verify
    p_verify = sub.add_parser("verify", help="Verify event log hash chains")
    p_verify.set_defaults(func=cmd_verify)

    # repair
    p_repair = sub.add_parser("repair", help="Repair event log hash chains")
    p_repair.set_defaults(func=cmd_repair)

    # patterns (legacy)
    p_patterns = sub.add_parser("patterns", help="List learned patterns (legacy)")
    p_patterns.set_defaults(func=cmd_patterns)

    # decisions (legacy)
    p_decisions = sub.add_parser("decisions", help="List architectural decisions")
    p_decisions.set_defaults(func=cmd_decisions)

    # add-decision (legacy)
    p_add_dec = sub.add_parser("add-decision", help="Add new decision (interactive)")
    p_add_dec.set_defaults(func=cmd_add_decision)

    # set-pref
    p_setp = sub.add_parser("set-pref", help="Set a preference key/value")
    p_setp.add_argument("key", type=str, help="Preference key")
    p_setp.add_argument("value", type=str, help="Preference value (python-literal ok)")
    p_setp.set_defaults(func=cmd_set_pref)

    # get-pref
    p_getp = sub.add_parser("get-pref", help="Get a preference value")
    p_getp.add_argument("key", type=str, help="Preference key")
    p_getp.set_defaults(func=cmd_get_pref)

    # context
    p_ctx = sub.add_parser("context", help="Show LLM context")
    p_ctx.add_argument("-f", "--file", type=str, help="File-centric context")
    p_ctx.add_argument("-p", "--patch-id", type=str, help="Patch-centric context")
    p_ctx.add_argument("-e", "--episode-id", type=str, help="Episode-centric context")
    p_ctx.set_defaults(func=cmd_context)

    # semantic-stats
    p_sem = sub.add_parser("semantic-stats", help="Show semantic index statistics")
    p_sem.set_defaults(func=cmd_semantic_stats)

    # decay
    p_decay = sub.add_parser("decay", help="Show/set file decay settings")
    p_decay.add_argument("-f", "--file", type=str, help="File path to query/set")
    p_decay.add_argument("--learn", action="store_true", help="Learn optimal decay for file")
    p_decay.add_argument("--set", type=float, help="Set decay minutes for file")
    p_decay.set_defaults(func=cmd_decay)

    return parser


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if not func:
        parser.print_help()
        sys.exit(1)
    func(args)


if __name__ == "__main__":
    main()
