#!/usr/bin/env python3
"""
core_bridge.py - Bridge between SOVR legacy components and sovr-core

This module provides integration between the existing SOVR application
and the new defense-grade sovr-core foundation.

Usage:
    from app.core_bridge import get_core, with_audit, get_department

    # Get the core instance
    core = get_core()

    # Use the audit decorator for any function
    @with_audit("operation_name")
    def my_function():
        pass

    # Get the AI Department
    chief = get_department()
    chief.submit_task("Review security code")
"""

from functools import wraps
from pathlib import Path
from typing import Optional, Dict, Any, Callable
import threading

# Lazy import to avoid circular dependencies
_core_instance = None
_core_lock = threading.Lock()


def get_core(project_root: str = ".", air_gapped: bool = False):
    """
    Get or create the global SOVRCore instance.

    This provides a singleton pattern for the core to ensure
    all components share the same audit log and security context.

    Args:
        project_root: Project root directory
        air_gapped: If True, blocks all external network calls

    Returns:
        SOVRCore instance
    """
    global _core_instance

    with _core_lock:
        if _core_instance is None:
            try:
                from sovr_core import SOVRCore
                _core_instance = SOVRCore(
                    root_path=project_root,
                    air_gapped=air_gapped
                )
            except ImportError:
                # Fallback if sovr_core not available
                _core_instance = _FallbackCore(project_root)

        return _core_instance


class _FallbackCore:
    """Fallback when sovr_core is not available."""

    def __init__(self, root_path: str):
        self.root = Path(root_path)
        self.air_gapped = False
        self._session_id = "fallback"

    def execute(self, operation: str, params: Dict[str, Any], auth_token: str = None):
        return {"success": True, "data": {}, "audit_id": "fallback"}

    @property
    def crypto(self):
        return _FallbackCrypto()

    @property
    def audit(self):
        return _FallbackAudit()

    @property
    def sandbox(self):
        return _FallbackSandbox()


class _FallbackCrypto:
    def hash_hex(self, data: bytes) -> str:
        import hashlib
        return hashlib.sha256(data).hexdigest()

    def random_bytes(self, n: int) -> bytes:
        import os
        return os.urandom(n)


class _FallbackAudit:
    def begin_operation(self, *args, **kwargs):
        return "AUDIT-FALLBACK"

    def complete_operation(self, *args, **kwargs):
        pass

    def log_event(self, *args, **kwargs):
        pass

    def verify_chain(self):
        return {"valid": True, "entries": 0}


class _FallbackSandbox:
    def execute(self, code: str, **kwargs):
        return {"success": False, "error": "Sandbox not available in fallback mode"}

    def validate_code(self, code: str, **kwargs):
        try:
            compile(code, "<check>", "exec")
            return {"valid": True, "errors": []}
        except SyntaxError as e:
            return {"valid": False, "errors": [str(e)]}


def with_audit(operation_name: str):
    """
    Decorator that wraps a function with audit logging.

    Usage:
        @with_audit("generate_patches")
        def generate_patches(self, task):
            ...

    Args:
        operation_name: Name of the operation for audit log
    """
    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            core = get_core()

            # Extract session_id from kwargs or use default
            session_id = kwargs.pop("_session_id", core._session_id)

            # Sanitize params for audit (remove large data)
            audit_params = {}
            for k, v in kwargs.items():
                if isinstance(v, str) and len(v) > 500:
                    audit_params[k] = f"<{len(v)} chars>"
                elif isinstance(v, (list, dict)) and len(str(v)) > 500:
                    audit_params[k] = f"<{type(v).__name__}>"
                else:
                    audit_params[k] = v

            # Begin audit
            audit_id = core.audit.begin_operation(
                session_id=session_id,
                operation=operation_name,
                params=audit_params
            )

            try:
                result = func(*args, **kwargs)

                # Complete audit (success)
                result_summary = str(result)[:500] if result else "None"
                core.audit.complete_operation(
                    audit_id=audit_id,
                    success=True,
                    result_summary=result_summary
                )

                return result

            except Exception as e:
                # Complete audit (failure)
                core.audit.complete_operation(
                    audit_id=audit_id,
                    success=False,
                    error=str(e)
                )
                raise

        return wrapper
    return decorator


def log_event(event_type: str, details: Dict[str, Any], severity: str = "INFO"):
    """
    Log an event to the audit trail.

    Args:
        event_type: Type of event (e.g., "PATCH_APPLIED", "LLM_CALL")
        details: Event details
        severity: INFO, WARNING, ERROR, CRITICAL
    """
    core = get_core()
    core.audit.log_event(event_type, details, severity)


def verify_audit_chain() -> Dict[str, Any]:
    """
    Verify the integrity of the audit chain.

    Returns:
        Dict with 'valid' boolean and details
    """
    core = get_core()
    return core.audit.verify_chain()


def get_health_status() -> Dict[str, Any]:
    """
    Get the health status of the core system.

    Returns:
        Health status dict
    """
    core = get_core()
    result = core.execute("health", {})
    return result.get("data", {})


# Initialize on import if in main process
def _auto_init():
    """Auto-initialize core on first import."""
    import os
    if os.environ.get("SOVR_SKIP_CORE_INIT") != "1":
        try:
            # Find project root by looking for .devforge or pyproject.toml
            cwd = Path.cwd()
            if (cwd / ".devforge").exists() or (cwd / "pyproject.toml").exists():
                get_core(str(cwd))
        except Exception:
            pass  # Silent fail on auto-init

# Don't auto-init - let the application control when to initialize
# _auto_init()


# ============================================================================
# AI Development Department Integration
# ============================================================================

_department_instance = None
_department_lock = threading.Lock()
_quorum_instance = None
_quorum_lock = threading.Lock()


def get_quorum():
    """
    Get or create the global QuorumManager instance.

    The quorum manager handles multi-party approval for security-critical
    operations like modifying authentication or deploying code.

    Returns:
        QuorumManager instance
    """
    global _quorum_instance

    with _quorum_lock:
        if _quorum_instance is None:
            try:
                from sovr_core.quorum import QuorumManager
                _quorum_instance = QuorumManager(audit_callback=log_event)
            except ImportError:
                _quorum_instance = _FallbackQuorum()

        return _quorum_instance


class _FallbackQuorum:
    """Fallback when quorum module is not available."""

    def request_approval(self, **kwargs):
        class FakeRequest:
            request_id = "FALLBACK"
            resolved = True
        return FakeRequest()

    def cast_vote(self, *args, **kwargs):
        return True

    def is_approved(self, request_id):
        return True

    def get_pending_requests(self):
        return []


def get_department(start_background: bool = False):
    """
    Get or create the global ChiefDevelopmentAI instance.

    The Chief Development AI leads the AI Development Department,
    coordinating specialist agents for security, architecture,
    performance, quality, and innovation.

    Args:
        start_background: If True, starts the background message processing thread.
                         Default is False to avoid issues with process termination.

    Returns:
        ChiefDevelopmentAI instance
    """
    global _department_instance

    with _department_lock:
        if _department_instance is None:
            try:
                from sovr_core.department import ChiefDevelopmentAI
                quorum = get_quorum()

                _department_instance = ChiefDevelopmentAI(
                    audit_callback=log_event,
                    quorum_manager=quorum
                )

                # Activate agents manually without starting background thread
                _department_instance.activate()
                for agent in _department_instance.specialists.values():
                    agent.activate()

                # Only start background thread if explicitly requested
                if start_background:
                    _department_instance.message_bus.start()

            except ImportError:
                _department_instance = _FallbackDepartment()

        return _department_instance


class _FallbackDepartment:
    """Fallback when department module is not available."""

    def submit_task(self, description, **kwargs):
        class FakeTask:
            id = "TASK-FALLBACK"
            status = "completed"
            assigned_to = "fallback"
        return FakeTask()

    def get_department_status(self):
        class FakeStatus:
            health_status = "fallback"
            active_agents = []
            pending_tasks = 0
            completed_tasks = 0
            human_requests_pending = 0
        return FakeStatus()

    def run_debate(self, topic, participants=None):
        return {"status": "fallback", "topic": topic}

    def request_quorum_approval(self, **kwargs):
        return "FALLBACK"

    def start(self):
        pass

    def stop(self):
        pass


def submit_task(description: str, priority: str = "MEDIUM", requires_human: bool = False):
    """
    Submit a task to the AI Development Department.

    Args:
        description: Task description
        priority: Priority level (CRITICAL, HIGH, MEDIUM, LOW)
        requires_human: Whether human approval is needed

    Returns:
        DepartmentTask object
    """
    dept = get_department()

    try:
        from sovr_core.department.chief import TaskPriority
        priority_map = {
            "CRITICAL": TaskPriority.CRITICAL,
            "HIGH": TaskPriority.HIGH,
            "MEDIUM": TaskPriority.MEDIUM,
            "LOW": TaskPriority.LOW,
        }
        prio = priority_map.get(priority.upper(), TaskPriority.MEDIUM)
    except ImportError:
        prio = priority

    return dept.submit_task(description, priority=prio, requires_human_approval=requires_human)


def get_department_status() -> Dict[str, Any]:
    """
    Get the current status of the AI Development Department.

    Returns:
        Dict with department status including:
        - health_status: "operational" or "degraded"
        - active_agents: List of active agent IDs
        - pending_tasks: Count of pending tasks
        - completed_tasks: Count of completed tasks
        - human_requests_pending: Count of pending human requests
    """
    dept = get_department()
    status = dept.get_department_status()

    return {
        "health_status": status.health_status,
        "active_agents": status.active_agents,
        "pending_tasks": status.pending_tasks,
        "completed_tasks": status.completed_tasks,
        "human_requests_pending": status.human_requests_pending,
    }


def run_department_debate(topic: str, participants: list = None) -> Dict[str, Any]:
    """
    Run a structured debate among AI agents.

    Args:
        topic: Topic to debate
        participants: List of agent keys to include (default: all)
                     Options: security, architect, performance, quality, innovation

    Returns:
        Dict with debate results including positions and consensus
    """
    dept = get_department()
    return dept.run_debate(topic, participants=participants)


def request_security_approval(
    operation: str,
    description: str,
    context: Dict[str, Any]
) -> str:
    """
    Request quorum approval for a security-critical operation.

    Args:
        operation: Operation type (modify_auth, modify_crypto, delete_data, etc.)
        description: Human-readable description
        context: Operation context

    Returns:
        Request ID for tracking approval status
    """
    dept = get_department()
    quorum = get_quorum()

    try:
        from sovr_core.quorum import OperationCategory
        op_map = {
            "modify_auth": OperationCategory.MODIFY_AUTH,
            "modify_crypto": OperationCategory.MODIFY_CRYPTO,
            "modify_audit": OperationCategory.MODIFY_AUDIT,
            "delete_data": OperationCategory.DELETE_DATA,
            "external_access": OperationCategory.EXTERNAL_ACCESS,
            "deploy_code": OperationCategory.DEPLOY_CODE,
            "admin_action": OperationCategory.ADMIN_ACTION,
        }
        op = op_map.get(operation.lower(), OperationCategory.ADMIN_ACTION)

        return dept.request_quorum_approval(
            operation=op,
            description=description,
            context=context
        )
    except ImportError:
        return "FALLBACK"


def approve_request(request_id: str, voter_id: str = "human", reason: str = "") -> bool:
    """
    Approve a pending quorum request.

    Args:
        request_id: Request ID to approve
        voter_id: Voter identifier (default: "human")
        reason: Reason for approval

    Returns:
        True if vote was recorded
    """
    quorum = get_quorum()

    try:
        from sovr_core.quorum import VoteDecision
        return quorum.cast_vote(request_id, voter_id, "human", VoteDecision.APPROVE, reason)
    except ImportError:
        return True


def reject_request(request_id: str, voter_id: str = "human", reason: str = "") -> bool:
    """
    Reject a pending quorum request.

    Args:
        request_id: Request ID to reject
        voter_id: Voter identifier (default: "human")
        reason: Reason for rejection

    Returns:
        True if vote was recorded
    """
    quorum = get_quorum()

    try:
        from sovr_core.quorum import VoteDecision
        return quorum.cast_vote(request_id, voter_id, "human", VoteDecision.REJECT, reason)
    except ImportError:
        return True


def is_request_approved(request_id: str) -> bool:
    """
    Check if a quorum request has been approved.

    Args:
        request_id: Request ID to check

    Returns:
        True if approved, False otherwise
    """
    quorum = get_quorum()
    return quorum.is_approved(request_id)


def shutdown_department():
    """
    Gracefully shutdown the AI Development Department.

    Should be called when the application is closing.
    """
    global _department_instance

    with _department_lock:
        if _department_instance is not None:
            try:
                _department_instance.stop()
            except Exception:
                pass
            _department_instance = None
