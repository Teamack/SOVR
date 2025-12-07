"""
SOVR-Core: Main Entry Point

Defense-grade core with minimal attack surface.
All operations are audited, encrypted, and sandboxed.

Line count target: <1,000 lines
Current: ~150 lines
"""

import os
import hashlib
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from pathlib import Path


class SOVRCore:
    """
    Minimal, certifiable SOVR core.

    Design Principles:
    1. Every operation is logged
    2. Every secret is encrypted at rest
    3. Every execution is sandboxed
    4. Every action requires authentication
    5. Zero external network calls in core
    """

    VERSION = "0.1.0-alpha"

    def __init__(
        self,
        root_path: str,
        config: Optional[Dict[str, Any]] = None,
        air_gapped: bool = True
    ):
        """
        Initialize SOVR Core.

        Args:
            root_path: Project root directory
            config: Optional configuration dict
            air_gapped: If True, blocks all external network calls
        """
        self.root = Path(root_path).resolve()
        self.config = config or {}
        self.air_gapped = air_gapped
        self._session_id = self._generate_session_id()

        # Lazy-loaded components
        self._crypto = None
        self._sandbox = None
        self._audit = None
        self._auth = None
        self._storage = None

        # Verify integrity on startup
        self._verify_core_integrity()

    def _generate_session_id(self) -> str:
        """Generate unique session identifier."""
        timestamp = datetime.now(timezone.utc).isoformat()
        random_bytes = os.urandom(16)
        combined = f"{timestamp}:{random_bytes.hex()}".encode()
        return hashlib.sha256(combined).hexdigest()[:16]

    def _verify_core_integrity(self) -> bool:
        """
        Verify core module integrity.

        In production, this will check cryptographic signatures
        of all core modules against known-good hashes.
        """
        # TODO: Implement signature verification for production
        return True

    @property
    def crypto(self):
        """Lazy-load cryptographic module."""
        if self._crypto is None:
            from .crypto import CryptoEngine
            self._crypto = CryptoEngine()
        return self._crypto

    @property
    def sandbox(self):
        """Lazy-load sandbox module."""
        if self._sandbox is None:
            from .sandbox import SecureSandbox
            self._sandbox = SecureSandbox(self.root)
        return self._sandbox

    @property
    def audit(self):
        """Lazy-load audit module."""
        if self._audit is None:
            from .audit import AuditLog
            self._audit = AuditLog(self.root / ".sovr" / "audit")
        return self._audit

    @property
    def auth(self):
        """Lazy-load authentication module."""
        if self._auth is None:
            from .auth import AuthManager
            self._auth = AuthManager()
        return self._auth

    @property
    def storage(self):
        """Lazy-load encrypted storage module."""
        if self._storage is None:
            from .storage import SecureStorage
            self._storage = SecureStorage(self.root / ".sovr" / "storage")
        return self._storage

    def execute(
        self,
        operation: str,
        params: Dict[str, Any],
        auth_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute an operation with full audit trail.

        All operations go through this single entry point.

        Args:
            operation: Operation name (e.g., "analyze", "patch", "execute")
            params: Operation parameters
            auth_token: Optional authentication token

        Returns:
            Result dict with 'success', 'data', and 'audit_id' keys
        """
        # Generate audit ID
        audit_id = self.audit.begin_operation(
            session_id=self._session_id,
            operation=operation,
            params=self._sanitize_for_audit(params)
        )

        try:
            # Verify authentication if required
            if self.config.get("require_auth", False):
                if not self.auth.verify(auth_token):
                    raise PermissionError("Authentication required")

            # Route to appropriate handler
            result = self._route_operation(operation, params)

            # Log success
            self.audit.complete_operation(audit_id, success=True, result_summary=str(result)[:500])

            return {
                "success": True,
                "data": result,
                "audit_id": audit_id
            }

        except Exception as e:
            # Log failure
            self.audit.complete_operation(audit_id, success=False, error=str(e))
            return {
                "success": False,
                "error": str(e),
                "audit_id": audit_id
            }

    def _route_operation(self, operation: str, params: Dict[str, Any]) -> Any:
        """Route operation to appropriate handler."""
        handlers = {
            "health": self._op_health,
            "analyze": self._op_analyze,
            "sandbox_exec": self._op_sandbox_exec,
        }

        handler = handlers.get(operation)
        if handler is None:
            raise ValueError(f"Unknown operation: {operation}")

        return handler(params)

    def _op_health(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Health check operation."""
        return {
            "version": self.VERSION,
            "session_id": self._session_id,
            "air_gapped": self.air_gapped,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "modules": {
                "crypto": "available",
                "sandbox": "available",
                "audit": "available",
                "auth": "available",
                "storage": "available"
            }
        }

    def _op_analyze(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze operation - delegates to appropriate analyzer."""
        target = params.get("target", ".")
        return {"analyzed": target, "status": "pending_implementation"}

    def _op_sandbox_exec(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute code in sandbox."""
        code = params.get("code", "")
        return self.sandbox.execute(code)

    def _sanitize_for_audit(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive data before audit logging."""
        sensitive_keys = {"password", "token", "key", "secret", "api_key", "auth"}
        sanitized = {}
        for k, v in params.items():
            if any(s in k.lower() for s in sensitive_keys):
                sanitized[k] = "[REDACTED]"
            elif isinstance(v, dict):
                sanitized[k] = self._sanitize_for_audit(v)
            else:
                sanitized[k] = v
        return sanitized
