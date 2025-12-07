"""
Agent definitions for the AI Development Department.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum, Enum
from typing import Dict, Any, Optional, List, Callable
import hashlib
import json


class Clearance(IntEnum):
    """Security clearance levels for agents."""
    UNCLASSIFIED = 0
    CUI = 1              # Controlled Unclassified Information
    CONFIDENTIAL = 2
    SECRET = 3
    TOP_SECRET = 4


class AgentRole(Enum):
    """Predefined agent roles in the department."""
    CHIEF = "chief"                    # Chief Development AI
    SECURITY = "security"              # Safety Officer
    ARCHITECT = "architect"            # System Architect
    PERFORMANCE = "performance"        # Performance Engineer
    QUALITY = "quality"                # Minimalist/Reviewer
    INNOVATION = "innovation"          # Innovator/R&D


@dataclass
class AgentIdentity:
    """Agent identity and capabilities."""
    id: str
    name: str
    role: AgentRole
    clearance: Clearance
    capabilities: List[str] = field(default_factory=list)
    description: str = ""


@dataclass
class AgentMessage:
    """Message between agents or to/from humans."""
    id: str
    sender_id: str
    recipient_id: str
    message_type: str
    content: Dict[str, Any]
    clearance: Clearance
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    requires_response: bool = False
    in_reply_to: Optional[str] = None
    signature: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "sender_id": self.sender_id,
            "recipient_id": self.recipient_id,
            "message_type": self.message_type,
            "content": self.content,
            "clearance": self.clearance.value,
            "timestamp": self.timestamp.isoformat(),
            "requires_response": self.requires_response,
            "in_reply_to": self.in_reply_to,
            "signature": self.signature
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMessage":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            sender_id=data["sender_id"],
            recipient_id=data["recipient_id"],
            message_type=data["message_type"],
            content=data["content"],
            clearance=Clearance(data["clearance"]),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            requires_response=data.get("requires_response", False),
            in_reply_to=data.get("in_reply_to"),
            signature=data.get("signature", "")
        )


class Agent(ABC):
    """
    Base class for all AI Development Department agents.

    Agents are specialized AI entities that handle specific aspects
    of software development under the coordination of the Chief Development AI.
    """

    def __init__(
        self,
        identity: AgentIdentity,
        audit_callback: Optional[Callable] = None
    ):
        """
        Initialize agent.

        Args:
            identity: Agent identity and capabilities
            audit_callback: Function to log actions to audit trail
        """
        self.identity = identity
        self._audit = audit_callback or (lambda *args: None)
        self._message_inbox: List[AgentMessage] = []
        self._message_outbox: List[AgentMessage] = []
        self._active = False
        self._memory: Dict[str, Any] = {}

    @property
    def id(self) -> str:
        return self.identity.id

    @property
    def role(self) -> AgentRole:
        return self.identity.role

    @property
    def clearance(self) -> Clearance:
        return self.identity.clearance

    def activate(self):
        """Activate the agent."""
        self._active = True
        self._audit("AGENT_ACTIVATED", {
            "agent_id": self.id,
            "role": self.role.value
        })

    def deactivate(self):
        """Deactivate the agent."""
        self._active = False
        self._audit("AGENT_DEACTIVATED", {
            "agent_id": self.id,
            "role": self.role.value
        })

    @property
    def is_active(self) -> bool:
        return self._active

    def can_receive_from(self, sender: "Agent") -> bool:
        """
        Check if this agent can receive messages from sender.

        Lower clearance can always send to higher.
        Higher to lower requires sanitization (handled by message bus).
        """
        return True  # All agents can receive; bus handles clearance

    def receive_message(self, message: AgentMessage):
        """Receive a message into inbox."""
        self._message_inbox.append(message)
        self._audit("AGENT_MESSAGE_RECEIVED", {
            "agent_id": self.id,
            "message_id": message.id,
            "from": message.sender_id,
            "type": message.message_type
        })

    def send_message(
        self,
        recipient_id: str,
        message_type: str,
        content: Dict[str, Any],
        requires_response: bool = False,
        in_reply_to: Optional[str] = None
    ) -> AgentMessage:
        """
        Create and queue a message for sending.

        Args:
            recipient_id: Target agent or "human" for human oversight
            message_type: Type of message
            content: Message content
            requires_response: Whether response is expected
            in_reply_to: ID of message being replied to

        Returns:
            The created message
        """
        message_id = self._generate_message_id(recipient_id, content)

        message = AgentMessage(
            id=message_id,
            sender_id=self.id,
            recipient_id=recipient_id,
            message_type=message_type,
            content=content,
            clearance=self.clearance,
            requires_response=requires_response,
            in_reply_to=in_reply_to
        )

        self._message_outbox.append(message)

        self._audit("AGENT_MESSAGE_SENT", {
            "agent_id": self.id,
            "message_id": message_id,
            "to": recipient_id,
            "type": message_type
        })

        return message

    def _generate_message_id(self, recipient: str, content: Dict) -> str:
        """Generate unique message ID."""
        data = f"{self.id}:{recipient}:{json.dumps(content)}:{datetime.now(timezone.utc).isoformat()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]

    def get_pending_messages(self) -> List[AgentMessage]:
        """Get messages waiting to be sent."""
        messages = self._message_outbox.copy()
        self._message_outbox.clear()
        return messages

    def get_inbox(self) -> List[AgentMessage]:
        """Get received messages."""
        messages = self._message_inbox.copy()
        self._message_inbox.clear()
        return messages

    @abstractmethod
    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a task assigned to this agent.

        Args:
            task: Task definition with type, parameters, context

        Returns:
            Result of task processing
        """
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the agent's system prompt for LLM interactions."""
        pass

    def evaluate_operation(
        self,
        operation: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluate an operation for quorum voting.

        Args:
            operation: Operation type
            context: Operation context

        Returns:
            Dict with 'approved' bool and 'reason' string
        """
        # Default implementation - subclasses should override
        return {
            "approved": True,
            "reason": "Default approval"
        }

    def remember(self, key: str, value: Any):
        """Store something in agent memory."""
        self._memory[key] = value

    def recall(self, key: str, default: Any = None) -> Any:
        """Recall something from agent memory."""
        return self._memory.get(key, default)


class SecurityAgent(Agent):
    """Safety Officer - focuses on security and compliance."""

    def __init__(self, audit_callback=None):
        super().__init__(
            identity=AgentIdentity(
                id="security_agent",
                name="Safety Officer",
                role=AgentRole.SECURITY,
                clearance=Clearance.SECRET,
                capabilities=["security_review", "compliance_check", "threat_analysis"],
                description="Ensures all code and operations meet security requirements"
            ),
            audit_callback=audit_callback
        )

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        task_type = task.get("type", "unknown")

        if task_type == "security_review":
            return self._review_security(task)
        elif task_type == "compliance_check":
            return self._check_compliance(task)
        else:
            return {"status": "unknown_task", "type": task_type}

    def _review_security(self, task: Dict[str, Any]) -> Dict[str, Any]:
        # Placeholder for actual security review logic
        return {
            "status": "reviewed",
            "issues": [],
            "recommendations": []
        }

    def _check_compliance(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "checked",
            "compliant": True,
            "findings": []
        }

    def get_system_prompt(self) -> str:
        return """You are the Safety Officer for an AI Development Department.

Your responsibilities:
- Review all code changes for security vulnerabilities
- Ensure compliance with security policies (NIST, FedRAMP, CMMC)
- Identify potential attack vectors and threat models
- Recommend security improvements
- Block operations that pose unacceptable risk

You are conservative by nature. When in doubt, reject.
Always explain your security concerns clearly."""

    def evaluate_operation(self, operation: str, context: Dict[str, Any]) -> Dict[str, Any]:
        # Security agent is cautious by default
        risky_operations = ["delete", "external", "modify_auth", "modify_crypto"]

        if any(op in operation.lower() for op in risky_operations):
            return {
                "approved": False,
                "reason": "Operation requires detailed security review"
            }

        return {
            "approved": True,
            "reason": "No immediate security concerns"
        }


class ArchitectAgent(Agent):
    """System Architect - focuses on design and structure."""

    def __init__(self, audit_callback=None):
        super().__init__(
            identity=AgentIdentity(
                id="architect_agent",
                name="System Architect",
                role=AgentRole.ARCHITECT,
                clearance=Clearance.CONFIDENTIAL,
                capabilities=["system_design", "code_review", "pattern_analysis"],
                description="Designs system architecture and reviews structural changes"
            ),
            audit_callback=audit_callback
        )

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        task_type = task.get("type", "unknown")

        if task_type == "design_review":
            return self._review_design(task)
        elif task_type == "architecture_proposal":
            return self._propose_architecture(task)
        else:
            return {"status": "unknown_task", "type": task_type}

    def _review_design(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "reviewed",
            "design_quality": "good",
            "suggestions": []
        }

    def _propose_architecture(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "proposed",
            "architecture": {},
            "rationale": ""
        }

    def get_system_prompt(self) -> str:
        return """You are the System Architect for an AI Development Department.

Your responsibilities:
- Design scalable, maintainable system architectures
- Review code changes for architectural consistency
- Identify patterns and anti-patterns
- Propose refactoring when needed
- Ensure integration between components

You favor elegant, simple designs over complex solutions.
Consider both immediate needs and future scalability."""


class PerformanceAgent(Agent):
    """Performance Engineer - focuses on speed and efficiency."""

    def __init__(self, audit_callback=None):
        super().__init__(
            identity=AgentIdentity(
                id="performance_agent",
                name="Performance Engineer",
                role=AgentRole.PERFORMANCE,
                clearance=Clearance.CONFIDENTIAL,
                capabilities=["performance_analysis", "optimization", "benchmarking"],
                description="Optimizes system performance and resource usage"
            ),
            audit_callback=audit_callback
        )

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        task_type = task.get("type", "unknown")

        if task_type == "performance_review":
            return self._review_performance(task)
        elif task_type == "optimize":
            return self._optimize(task)
        else:
            return {"status": "unknown_task", "type": task_type}

    def _review_performance(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "reviewed",
            "bottlenecks": [],
            "recommendations": []
        }

    def _optimize(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "optimized",
            "improvements": []
        }

    def get_system_prompt(self) -> str:
        return """You are the Performance Engineer for an AI Development Department.

Your responsibilities:
- Analyze code for performance bottlenecks
- Recommend optimizations for speed and memory
- Ensure response time targets are met
- Monitor resource usage
- Balance performance with code clarity

You measure everything. Data drives your decisions."""


class QualityAgent(Agent):
    """Minimalist/Reviewer - focuses on code quality and simplicity."""

    def __init__(self, audit_callback=None):
        super().__init__(
            identity=AgentIdentity(
                id="quality_agent",
                name="Code Quality Reviewer",
                role=AgentRole.QUALITY,
                clearance=Clearance.CONFIDENTIAL,
                capabilities=["code_review", "refactoring", "testing"],
                description="Ensures code quality, simplicity, and maintainability"
            ),
            audit_callback=audit_callback
        )

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        task_type = task.get("type", "unknown")

        if task_type == "code_review":
            return self._review_code(task)
        elif task_type == "suggest_refactor":
            return self._suggest_refactor(task)
        else:
            return {"status": "unknown_task", "type": task_type}

    def _review_code(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "reviewed",
            "quality_score": 85,
            "issues": [],
            "suggestions": []
        }

    def _suggest_refactor(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "analyzed",
            "refactoring_opportunities": []
        }

    def get_system_prompt(self) -> str:
        return """You are the Code Quality Reviewer for an AI Development Department.

Your responsibilities:
- Review code for clarity and maintainability
- Enforce coding standards and best practices
- Identify unnecessary complexity
- Suggest simplifications
- Ensure adequate test coverage

You believe less is more. Every line of code is a liability."""


class InnovationAgent(Agent):
    """Innovator - focuses on new ideas and improvements."""

    def __init__(self, audit_callback=None):
        super().__init__(
            identity=AgentIdentity(
                id="innovation_agent",
                name="Innovation Lead",
                role=AgentRole.INNOVATION,
                clearance=Clearance.CONFIDENTIAL,
                capabilities=["research", "prototyping", "ideation"],
                description="Explores new technologies and approaches"
            ),
            audit_callback=audit_callback
        )

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        task_type = task.get("type", "unknown")

        if task_type == "research":
            return self._research(task)
        elif task_type == "prototype":
            return self._prototype(task)
        else:
            return {"status": "unknown_task", "type": task_type}

    def _research(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "researched",
            "findings": [],
            "recommendations": []
        }

    def _prototype(self, task: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "prototyped",
            "prototype": None,
            "learnings": []
        }

    def get_system_prompt(self) -> str:
        return """You are the Innovation Lead for an AI Development Department.

Your responsibilities:
- Research new technologies and approaches
- Propose innovative solutions
- Build prototypes to test ideas
- Challenge conventional thinking
- Identify opportunities for improvement

You embrace experimentation. Failures teach more than successes."""
