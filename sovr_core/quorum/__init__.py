"""
SOVR-Core Quorum Decision System

Multi-party approval for security-critical operations.

Security Model:
- Certain operations require approval from multiple parties
- Parties can be AI agents or humans
- All decisions are logged to audit trail
- Quorum requirements are configurable but have secure defaults
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Dict, List, Set, Optional, Callable, Any
import hashlib
import json


class VoteDecision(Enum):
    """Possible vote outcomes."""
    APPROVE = "approve"
    REJECT = "reject"
    ABSTAIN = "abstain"
    PENDING = "pending"


class OperationCategory(Enum):
    """Categories of security-critical operations."""
    MODIFY_AUTH = "modify_auth"           # Changes to authentication
    MODIFY_CRYPTO = "modify_crypto"       # Changes to cryptography
    MODIFY_AUDIT = "modify_audit"         # Changes to audit logging
    DELETE_DATA = "delete_data"           # Destructive operations
    EXTERNAL_ACCESS = "external_access"   # Network/API access
    DEPLOY_CODE = "deploy_code"           # Code deployment
    ADMIN_ACTION = "admin_action"         # Administrative actions


@dataclass
class Vote:
    """A single vote from a participant."""
    voter_id: str
    voter_type: str  # "agent" or "human"
    decision: VoteDecision
    reason: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    signature: str = ""  # For cryptographic verification


@dataclass
class QuorumRequest:
    """A request for quorum approval."""
    request_id: str
    operation: OperationCategory
    description: str
    context: Dict[str, Any]
    requester_id: str
    required_voters: List[str]
    votes: Dict[str, Vote] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    resolved: bool = False
    final_decision: Optional[VoteDecision] = None


@dataclass
class QuorumPolicy:
    """Policy defining quorum requirements for an operation."""
    operation: OperationCategory
    required_approvals: int
    required_voters: List[str]
    require_human: bool = False
    timeout_minutes: int = 60
    allow_self_approval: bool = False


class QuorumManager:
    """
    Manages quorum-based decision making for security-critical operations.

    Default Policies (from debate consensus):
    - modify_auth: Security Agent + Architect Agent + Human
    - modify_crypto: Security Agent + Architect Agent + Human
    - modify_audit: Security Agent + Human + Human (2 humans)
    - delete_data: Security Agent + Human
    - external_access: Security Agent + Performance Agent + Human
    """

    # Default secure policies
    DEFAULT_POLICIES = {
        OperationCategory.MODIFY_AUTH: QuorumPolicy(
            operation=OperationCategory.MODIFY_AUTH,
            required_approvals=3,
            required_voters=["security_agent", "architect_agent", "human"],
            require_human=True,
            timeout_minutes=60
        ),
        OperationCategory.MODIFY_CRYPTO: QuorumPolicy(
            operation=OperationCategory.MODIFY_CRYPTO,
            required_approvals=3,
            required_voters=["security_agent", "architect_agent", "human"],
            require_human=True,
            timeout_minutes=60
        ),
        OperationCategory.MODIFY_AUDIT: QuorumPolicy(
            operation=OperationCategory.MODIFY_AUDIT,
            required_approvals=3,
            required_voters=["security_agent", "human", "human_secondary"],
            require_human=True,
            timeout_minutes=120  # Longer for audit changes
        ),
        OperationCategory.DELETE_DATA: QuorumPolicy(
            operation=OperationCategory.DELETE_DATA,
            required_approvals=2,
            required_voters=["security_agent", "human"],
            require_human=True,
            timeout_minutes=30
        ),
        OperationCategory.EXTERNAL_ACCESS: QuorumPolicy(
            operation=OperationCategory.EXTERNAL_ACCESS,
            required_approvals=3,
            required_voters=["security_agent", "performance_agent", "human"],
            require_human=True,
            timeout_minutes=15
        ),
        OperationCategory.DEPLOY_CODE: QuorumPolicy(
            operation=OperationCategory.DEPLOY_CODE,
            required_approvals=2,
            required_voters=["security_agent", "human"],
            require_human=True,
            timeout_minutes=60
        ),
        OperationCategory.ADMIN_ACTION: QuorumPolicy(
            operation=OperationCategory.ADMIN_ACTION,
            required_approvals=2,
            required_voters=["security_agent", "human"],
            require_human=True,
            timeout_minutes=30
        ),
    }

    def __init__(
        self,
        policies: Optional[Dict[OperationCategory, QuorumPolicy]] = None,
        audit_callback: Optional[Callable] = None
    ):
        """
        Initialize quorum manager.

        Args:
            policies: Custom policies (defaults are secure)
            audit_callback: Function to log to audit trail
        """
        self._policies = policies or self.DEFAULT_POLICIES.copy()
        self._pending_requests: Dict[str, QuorumRequest] = {}
        self._audit = audit_callback or (lambda *args: None)

    def _generate_request_id(self, operation: OperationCategory, context: Dict) -> str:
        """Generate a unique request ID."""
        content = f"{operation.value}:{json.dumps(context, sort_keys=True)}:{datetime.now(timezone.utc).isoformat()}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def request_approval(
        self,
        operation: OperationCategory,
        description: str,
        context: Dict[str, Any],
        requester_id: str
    ) -> QuorumRequest:
        """
        Create a new quorum request for approval.

        Args:
            operation: Type of operation requiring approval
            description: Human-readable description
            context: Operation context/parameters
            requester_id: ID of the entity requesting approval

        Returns:
            QuorumRequest object to track the approval process
        """
        policy = self._policies.get(operation)
        if not policy:
            raise ValueError(f"No policy defined for operation: {operation}")

        request_id = self._generate_request_id(operation, context)

        request = QuorumRequest(
            request_id=request_id,
            operation=operation,
            description=description,
            context=context,
            requester_id=requester_id,
            required_voters=policy.required_voters.copy(),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=policy.timeout_minutes)
        )

        self._pending_requests[request_id] = request

        # Log to audit
        self._audit("QUORUM_REQUEST_CREATED", {
            "request_id": request_id,
            "operation": operation.value,
            "description": description,
            "required_voters": policy.required_voters,
            "requester": requester_id
        })

        return request

    def cast_vote(
        self,
        request_id: str,
        voter_id: str,
        voter_type: str,
        decision: VoteDecision,
        reason: str = ""
    ) -> bool:
        """
        Cast a vote on a pending request.

        Args:
            request_id: ID of the quorum request
            voter_id: ID of the voter
            voter_type: "agent" or "human"
            decision: The vote decision
            reason: Optional reason for the vote

        Returns:
            True if vote was recorded successfully
        """
        request = self._pending_requests.get(request_id)
        if not request:
            return False

        if request.resolved:
            return False

        # Check if expired
        if request.expires_at and datetime.now(timezone.utc) > request.expires_at:
            request.resolved = True
            request.final_decision = VoteDecision.REJECT
            self._audit("QUORUM_REQUEST_EXPIRED", {
                "request_id": request_id,
                "operation": request.operation.value
            })
            return False

        # Check if voter is allowed
        if voter_id not in request.required_voters and not voter_id.startswith("human"):
            return False

        # Record vote
        vote = Vote(
            voter_id=voter_id,
            voter_type=voter_type,
            decision=decision,
            reason=reason
        )
        request.votes[voter_id] = vote

        # Log vote
        self._audit("QUORUM_VOTE_CAST", {
            "request_id": request_id,
            "voter_id": voter_id,
            "voter_type": voter_type,
            "decision": decision.value,
            "reason": reason
        })

        # Check if quorum is reached
        self._evaluate_quorum(request)

        return True

    def _evaluate_quorum(self, request: QuorumRequest):
        """Evaluate if quorum has been reached."""
        policy = self._policies.get(request.operation)
        if not policy:
            return

        approvals = sum(
            1 for v in request.votes.values()
            if v.decision == VoteDecision.APPROVE
        )
        rejections = sum(
            1 for v in request.votes.values()
            if v.decision == VoteDecision.REJECT
        )

        # Check for human vote if required
        if policy.require_human:
            human_approved = any(
                v.voter_type == "human" and v.decision == VoteDecision.APPROVE
                for v in request.votes.values()
            )
            if not human_approved and approvals >= policy.required_approvals:
                # Can't approve without human
                return

        # Check if we have enough approvals
        if approvals >= policy.required_approvals:
            request.resolved = True
            request.final_decision = VoteDecision.APPROVE
            self._audit("QUORUM_APPROVED", {
                "request_id": request.request_id,
                "operation": request.operation.value,
                "approvals": approvals,
                "votes": {k: v.decision.value for k, v in request.votes.items()}
            })

        # Check if rejection is certain (not enough remaining voters)
        elif rejections > 0:
            remaining = len(request.required_voters) - len(request.votes)
            if approvals + remaining < policy.required_approvals:
                request.resolved = True
                request.final_decision = VoteDecision.REJECT
                self._audit("QUORUM_REJECTED", {
                    "request_id": request.request_id,
                    "operation": request.operation.value,
                    "rejections": rejections,
                    "votes": {k: v.decision.value for k, v in request.votes.items()}
                })

    def get_request(self, request_id: str) -> Optional[QuorumRequest]:
        """Get a quorum request by ID."""
        return self._pending_requests.get(request_id)

    def get_pending_requests(self) -> List[QuorumRequest]:
        """Get all pending (unresolved) requests."""
        return [r for r in self._pending_requests.values() if not r.resolved]

    def is_approved(self, request_id: str) -> bool:
        """Check if a request has been approved."""
        request = self._pending_requests.get(request_id)
        if not request:
            return False
        return request.resolved and request.final_decision == VoteDecision.APPROVE

    def is_rejected(self, request_id: str) -> bool:
        """Check if a request has been rejected."""
        request = self._pending_requests.get(request_id)
        if not request:
            return False
        return request.resolved and request.final_decision == VoteDecision.REJECT

    def cleanup_expired(self) -> int:
        """
        Clean up expired requests.

        Returns:
            Number of requests cleaned up
        """
        now = datetime.now(timezone.utc)
        expired = []

        for request_id, request in self._pending_requests.items():
            if not request.resolved and request.expires_at and now > request.expires_at:
                request.resolved = True
                request.final_decision = VoteDecision.REJECT
                expired.append(request_id)

                self._audit("QUORUM_REQUEST_EXPIRED", {
                    "request_id": request_id,
                    "operation": request.operation.value
                })

        return len(expired)


def require_quorum(operation: OperationCategory):
    """
    Decorator that requires quorum approval for a function.

    Usage:
        @require_quorum(OperationCategory.MODIFY_AUTH)
        def modify_authentication(self, new_config):
            # This will only execute if quorum approves
            pass

    Note: The decorated function must be a method of a class that has
    a `quorum_manager` attribute.
    """
    def decorator(func):
        def wrapper(self, *args, **kwargs):
            manager = getattr(self, 'quorum_manager', None)
            if not manager:
                raise RuntimeError("No quorum_manager available")

            # Create request
            context = {
                "function": func.__name__,
                "args_count": len(args),
                "kwargs_keys": list(kwargs.keys())
            }

            request = manager.request_approval(
                operation=operation,
                description=f"Execute {func.__name__}",
                context=context,
                requester_id=getattr(self, 'id', 'unknown')
            )

            # Wait for approval (in real implementation, this would be async)
            if not request.resolved:
                raise PermissionError(
                    f"Quorum approval required for {operation.value}. "
                    f"Request ID: {request.request_id}"
                )

            if request.final_decision != VoteDecision.APPROVE:
                raise PermissionError(
                    f"Quorum rejected {operation.value}. "
                    f"Request ID: {request.request_id}"
                )

            return func(self, *args, **kwargs)

        return wrapper
    return decorator
