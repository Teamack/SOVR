#!/usr/bin/env python3
"""
agent_callbacks.py - Callback System for GUI Integration
=========================================================

Provides a unified callback/observer pattern for all SOVR agents,
enabling real-time GUI updates during agent operations.

Usage:
    agent = SomeAgent(project_root)
    agent.add_callback(my_callback_function)
    agent.do_something()  # Will trigger callbacks

Callback signature:
    def callback(event_type: str, data: dict) -> None
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Any, Optional
from enum import Enum
import threading


class EventType(Enum):
    """Types of events agents can emit."""
    # Lifecycle events
    STARTED = "started"
    COMPLETED = "completed"
    FAILED = "failed"

    # Progress events
    PROGRESS = "progress"
    PHASE_CHANGE = "phase_change"

    # Data events
    RESULT = "result"
    WARNING = "warning"
    INFO = "info"

    # Specific events
    FILE_INDEXED = "file_indexed"
    ISSUE_FOUND = "issue_found"
    PATCH_GENERATED = "patch_generated"
    PATCH_APPLIED = "patch_applied"
    TEST_RESULT = "test_result"
    COMMIT_ANALYZED = "commit_analyzed"


@dataclass
class AgentEvent:
    """An event emitted by an agent."""
    event_type: EventType
    agent_name: str
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    thread_id: Optional[int] = None

    def __post_init__(self):
        if self.thread_id is None:
            self.thread_id = threading.current_thread().ident


# Type for callback functions
CallbackType = Callable[[AgentEvent], None]


class CallbackMixin:
    """
    Mixin class that adds callback support to any agent.

    Add this as a base class to enable callback functionality:

        class MyAgent(CallbackMixin):
            def __init__(self):
                super().__init__()
                self.agent_name = "MyAgent"

            def do_work(self):
                self._emit(EventType.STARTED, {"task": "working"})
                # ... do work ...
                self._emit(EventType.COMPLETED, {"result": "done"})
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._callbacks: List[CallbackType] = []
        self._callback_lock = threading.Lock()
        self.agent_name: str = self.__class__.__name__

    def add_callback(self, callback: CallbackType) -> None:
        """Add a callback function."""
        with self._callback_lock:
            if callback not in self._callbacks:
                self._callbacks.append(callback)

    def remove_callback(self, callback: CallbackType) -> None:
        """Remove a callback function."""
        with self._callback_lock:
            if callback in self._callbacks:
                self._callbacks.remove(callback)

    def clear_callbacks(self) -> None:
        """Remove all callbacks."""
        with self._callback_lock:
            self._callbacks.clear()

    def _emit(self, event_type: EventType, data: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        event = AgentEvent(
            event_type=event_type,
            agent_name=self.agent_name,
            data=data,
        )

        with self._callback_lock:
            callbacks = self._callbacks.copy()

        for callback in callbacks:
            try:
                callback(event)
            except Exception as e:
                # Don't let callback errors break the agent
                pass

    def _emit_progress(self, current: int, total: int, message: str = "") -> None:
        """Convenience method for progress events."""
        self._emit(EventType.PROGRESS, {
            "current": current,
            "total": total,
            "percent": (current / total * 100) if total > 0 else 0,
            "message": message,
        })

    def _emit_result(self, result: Any, metadata: Optional[Dict] = None) -> None:
        """Convenience method for result events."""
        self._emit(EventType.RESULT, {
            "result": result,
            "metadata": metadata or {},
        })


class AgentManager:
    """
    Centralized manager for all SOVR agents.

    Handles:
    - Agent initialization and lifecycle
    - Unified callback routing
    - Thread-safe operations
    - Status tracking
    """

    def __init__(self, project_root: str, quiet: bool = True):
        self.project_root = project_root
        self.quiet = quiet

        self._agents: Dict[str, Any] = {}
        self._status: Dict[str, str] = {}
        self._callbacks: List[CallbackType] = []
        self._lock = threading.Lock()

    def add_callback(self, callback: CallbackType) -> None:
        """Add global callback for all agents."""
        self._callbacks.append(callback)

    def _route_callback(self, event: AgentEvent) -> None:
        """Route agent event to global callbacks."""
        for callback in self._callbacks:
            try:
                callback(event)
            except Exception:
                pass

    def initialize_all(self, on_progress: Optional[Callable[[str, float], None]] = None) -> Dict[str, bool]:
        """
        Initialize all agents.

        Returns dict of agent_name -> success status.
        """
        results = {}
        agents_to_init = [
            ("indexer", self._init_indexer),
            ("memory", self._init_memory),
            ("oracle", self._init_oracle),
            ("temporal", self._init_temporal),
            ("impact", self._init_impact),
            ("memgrid", self._init_memgrid),
            ("forge", self._init_forge),
            ("healing", self._init_healing),
        ]

        total = len(agents_to_init)
        for i, (name, init_fn) in enumerate(agents_to_init):
            if on_progress:
                on_progress(f"Initializing {name}...", (i + 1) / total)

            try:
                agent = init_fn()
                if agent:
                    with self._lock:
                        self._agents[name] = agent
                        self._status[name] = "ready"

                    # Add callback routing if agent supports it
                    if hasattr(agent, "add_callback"):
                        agent.add_callback(self._route_callback)

                    results[name] = True
                else:
                    results[name] = False
                    self._status[name] = "failed"
            except Exception as e:
                results[name] = False
                self._status[name] = f"error: {e}"

        return results

    def get(self, name: str) -> Optional[Any]:
        """Get an agent by name."""
        with self._lock:
            return self._agents.get(name)

    def get_status(self, name: str) -> str:
        """Get agent status."""
        with self._lock:
            return self._status.get(name, "unknown")

    def get_all_status(self) -> Dict[str, str]:
        """Get status of all agents."""
        with self._lock:
            return self._status.copy()

    # Agent initialization methods
    def _init_indexer(self):
        from app.codebase_indexer import CodebaseIndexer
        indexer = CodebaseIndexer(self.project_root, quiet=self.quiet)
        indexer.index()
        return indexer

    def _init_memory(self):
        from app.project_memory import ProjectMemory
        return ProjectMemory(self.project_root)

    def _init_oracle(self):
        from app.oracle_analyzer import OracleAnalyzer
        return OracleAnalyzer(self.project_root)

    def _init_temporal(self):
        from app.temporal_inteligence import TemporalIntelligence
        return TemporalIntelligence(self.project_root)

    def _init_impact(self):
        from app.impact_analyzer import ImpactAnalyzer
        return ImpactAnalyzer(
            self.project_root,
            indexer=self._agents.get("indexer"),
            oracle=self._agents.get("oracle"),
            temporal=self._agents.get("temporal"),
            memory=self._agents.get("memory"),
            quiet=self.quiet,
        )

    def _init_memgrid(self):
        from app.memory.memory_grid import MemoryGrid
        return MemoryGrid(self.project_root, quiet=self.quiet)

    def _init_forge(self):
        from app.forge_agent import ForgeAgent
        return ForgeAgent(
            self.project_root,
            project_memory=self._agents.get("memory"),
            quiet=self.quiet,
        )

    def _init_healing(self):
        from app.self_healing import SelfHealingEngine
        return SelfHealingEngine(
            self.project_root,
            oracle=self._agents.get("oracle"),
            forge=self._agents.get("forge"),
            memory=self._agents.get("memory"),
            quiet=self.quiet,
        )


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_progress_callback(on_update: Callable[[str, float], None]) -> CallbackType:
    """
    Create a callback that translates agent events to progress updates.

    Args:
        on_update: Function that takes (message, progress_percent)

    Returns:
        Callback function for use with agents
    """
    def callback(event: AgentEvent) -> None:
        if event.event_type == EventType.PROGRESS:
            percent = event.data.get("percent", 0) / 100
            message = event.data.get("message", "")
            on_update(message, percent)
        elif event.event_type == EventType.STARTED:
            on_update(f"{event.agent_name} started", 0.0)
        elif event.event_type == EventType.COMPLETED:
            on_update(f"{event.agent_name} completed", 1.0)
        elif event.event_type == EventType.FAILED:
            error = event.data.get("error", "Unknown error")
            on_update(f"{event.agent_name} failed: {error}", 1.0)

    return callback


def create_log_callback(log_fn: Callable[[str, str], None]) -> CallbackType:
    """
    Create a callback that logs agent events.

    Args:
        log_fn: Function that takes (message, level)

    Returns:
        Callback function for use with agents
    """
    def callback(event: AgentEvent) -> None:
        level = "info"
        if event.event_type == EventType.WARNING:
            level = "warning"
        elif event.event_type == EventType.FAILED:
            level = "error"
        elif event.event_type == EventType.COMPLETED:
            level = "success"

        message = f"[{event.agent_name}] {event.event_type.value}"
        if event.data:
            details = event.data.get("message", "") or event.data.get("error", "")
            if details:
                message += f": {details}"

        log_fn(message, level)

    return callback
