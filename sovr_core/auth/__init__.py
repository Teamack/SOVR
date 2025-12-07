"""
SOVR-Core Authentication Module

Zero-trust authentication and authorization.

Security Model:
- Token-based authentication
- Role-based access control (RBAC)
- Session management with timeouts
- Multi-factor ready
"""

import os
import hashlib
import hmac
import secrets
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional, Set
from dataclasses import dataclass, field


@dataclass
class Session:
    """Active session record."""
    session_id: str
    user_id: str
    roles: Set[str]
    created_at: datetime
    expires_at: datetime
    last_activity: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


@dataclass
class Permission:
    """Permission definition."""
    name: str
    description: str
    operations: Set[str] = field(default_factory=set)


class AuthManager:
    """
    Authentication and authorization manager.

    Implements:
    - Secure token generation and validation
    - Session management with expiration
    - Role-based access control
    - Rate limiting hooks
    """

    # Default session duration
    SESSION_DURATION = timedelta(hours=8)

    # Token format: prefix.payload.signature
    TOKEN_PREFIX = "sovr"

    def __init__(self, secret_key: Optional[bytes] = None):
        """
        Initialize auth manager.

        Args:
            secret_key: Secret for token signing (generated if not provided)
        """
        self._secret_key = secret_key or secrets.token_bytes(32)
        self._sessions: Dict[str, Session] = {}

        # Default roles and permissions
        self._roles: Dict[str, Set[str]] = {
            "admin": {"*"},  # All permissions
            "developer": {"read", "write", "execute", "analyze"},
            "analyst": {"read", "analyze"},
            "viewer": {"read"}
        }

    def create_session(
        self,
        user_id: str,
        roles: Set[str],
        duration: Optional[timedelta] = None,
        ip_address: Optional[str] = None
    ) -> str:
        """
        Create a new authenticated session.

        Args:
            user_id: User identifier
            roles: Set of role names
            duration: Optional custom session duration
            ip_address: Client IP for audit

        Returns:
            Session token
        """
        now = datetime.now(timezone.utc)
        duration = duration or self.SESSION_DURATION

        session_id = secrets.token_urlsafe(24)

        session = Session(
            session_id=session_id,
            user_id=user_id,
            roles=roles,
            created_at=now,
            expires_at=now + duration,
            last_activity=now,
            ip_address=ip_address
        )

        self._sessions[session_id] = session

        # Generate signed token
        return self._sign_token(session_id)

    def _sign_token(self, session_id: str) -> str:
        """Create a signed token for a session."""
        payload = f"{session_id}"
        signature = hmac.new(
            self._secret_key,
            payload.encode(),
            hashlib.sha256
        ).hexdigest()[:32]

        return f"{self.TOKEN_PREFIX}.{payload}.{signature}"

    def _verify_token_signature(self, token: str) -> Optional[str]:
        """
        Verify token signature and extract session ID.

        Returns session_id if valid, None otherwise.
        """
        try:
            parts = token.split(".")
            if len(parts) != 3 or parts[0] != self.TOKEN_PREFIX:
                return None

            _, payload, signature = parts

            expected_sig = hmac.new(
                self._secret_key,
                payload.encode(),
                hashlib.sha256
            ).hexdigest()[:32]

            if hmac.compare_digest(signature, expected_sig):
                return payload
            return None

        except Exception:
            return None

    def verify(self, token: Optional[str]) -> bool:
        """
        Verify a token is valid and session is active.

        Args:
            token: Authentication token

        Returns:
            True if token is valid and session is active
        """
        if not token:
            return False

        session_id = self._verify_token_signature(token)
        if not session_id:
            return False

        session = self._sessions.get(session_id)
        if not session:
            return False

        now = datetime.now(timezone.utc)
        if now > session.expires_at:
            del self._sessions[session_id]
            return False

        # Update last activity
        session.last_activity = now
        return True

    def get_session(self, token: str) -> Optional[Session]:
        """Get session details for a token."""
        session_id = self._verify_token_signature(token)
        if session_id:
            return self._sessions.get(session_id)
        return None

    def check_permission(
        self,
        token: str,
        operation: str
    ) -> bool:
        """
        Check if token has permission for an operation.

        Args:
            token: Authentication token
            operation: Operation to check

        Returns:
            True if permitted
        """
        session = self.get_session(token)
        if not session:
            return False

        # Check each role for permission
        for role in session.roles:
            role_perms = self._roles.get(role, set())
            if "*" in role_perms or operation in role_perms:
                return True

        return False

    def revoke_session(self, token: str) -> bool:
        """
        Revoke a session (logout).

        Args:
            token: Session token to revoke

        Returns:
            True if session was found and revoked
        """
        session_id = self._verify_token_signature(token)
        if session_id and session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def cleanup_expired(self) -> int:
        """
        Clean up expired sessions.

        Returns:
            Number of sessions cleaned up
        """
        now = datetime.now(timezone.utc)
        expired = [
            sid for sid, s in self._sessions.items()
            if now > s.expires_at
        ]

        for sid in expired:
            del self._sessions[sid]

        return len(expired)

    @property
    def active_session_count(self) -> int:
        """Number of active sessions."""
        return len(self._sessions)
