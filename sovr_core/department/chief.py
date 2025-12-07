"""
Chief Development AI - Orchestrates the AI Development Department.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional, Callable
from enum import Enum

from .agents import (
    Agent, AgentIdentity, AgentRole, AgentMessage, Clearance,
    SecurityAgent, ArchitectAgent, PerformanceAgent,
    QualityAgent, InnovationAgent
)
from .protocol import MessageBus, MessageType
from ..quorum import QuorumManager, OperationCategory, VoteDecision


class TaskPriority(Enum):
    """Task priority levels."""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4


class TaskStatus(Enum):
    """Task status."""
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


@dataclass
class DepartmentTask:
    """A task for the department to complete."""
    id: str
    description: str
    priority: TaskPriority
    status: TaskStatus = TaskStatus.PENDING
    assigned_to: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    result: Optional[Dict[str, Any]] = None
    subtasks: List["DepartmentTask"] = field(default_factory=list)
    requires_human_approval: bool = False


@dataclass
class DepartmentReport:
    """Status report from the department."""
    timestamp: datetime
    active_agents: List[str]
    pending_tasks: int
    completed_tasks: int
    human_requests_pending: int
    health_status: str
    details: Dict[str, Any] = field(default_factory=dict)


class ChiefDevelopmentAI(Agent):
    """
    Chief Development AI - Leads the AI Development Department.

    Responsibilities:
    - Task delegation to specialist agents
    - Conflict resolution (debate system)
    - Human escalation decisions
    - Knowledge synthesis
    - Department coordination
    """

    def __init__(
        self,
        audit_callback: Optional[Callable] = None,
        quorum_manager: Optional[QuorumManager] = None
    ):
        """
        Initialize the Chief Development AI.

        Args:
            audit_callback: Function to log actions to audit trail
            quorum_manager: Quorum manager for security-critical decisions
        """
        super().__init__(
            identity=AgentIdentity(
                id="chief_ai",
                name="Chief Development AI",
                role=AgentRole.CHIEF,
                clearance=Clearance.SECRET,
                capabilities=[
                    "task_delegation",
                    "conflict_resolution",
                    "human_escalation",
                    "knowledge_synthesis"
                ],
                description="Leads the AI Development Department"
            ),
            audit_callback=audit_callback
        )

        # Department components
        self.message_bus = MessageBus(audit_callback=audit_callback)
        self.quorum_manager = quorum_manager or QuorumManager(
            audit_callback=audit_callback
        )

        # Task management
        self._tasks: Dict[str, DepartmentTask] = {}
        self._task_counter = 0

        # Initialize specialist agents
        self._init_specialists()

        # Register self with message bus
        self.message_bus.register_agent(self)

    def _init_specialists(self):
        """Initialize specialist agents."""
        self.specialists: Dict[str, Agent] = {
            "security": SecurityAgent(audit_callback=self._audit),
            "architect": ArchitectAgent(audit_callback=self._audit),
            "performance": PerformanceAgent(audit_callback=self._audit),
            "quality": QualityAgent(audit_callback=self._audit),
            "innovation": InnovationAgent(audit_callback=self._audit),
        }

        for agent in self.specialists.values():
            self.message_bus.register_agent(agent)
            agent.activate()

    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process a task (implementation of abstract method)."""
        task_type = task.get("type", "unknown")

        if task_type == "coordinate":
            return self._coordinate_task(task)
        elif task_type == "resolve_conflict":
            return self._resolve_conflict(task)
        else:
            return {"status": "delegated", "message": "Task delegated to specialists"}

    def _coordinate_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Coordinate a complex task across specialists."""
        return {
            "status": "coordinating",
            "specialists_involved": list(self.specialists.keys())
        }

    def _resolve_conflict(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Resolve a conflict between agents."""
        return {
            "status": "resolved",
            "resolution": "consensus_reached"
        }

    def get_system_prompt(self) -> str:
        return """You are the Chief Development AI, leading an AI Development Department.

Your team consists of:
- Safety Officer: Security and compliance
- System Architect: Design and structure
- Performance Engineer: Speed and efficiency
- Code Quality Reviewer: Simplicity and maintainability
- Innovation Lead: New ideas and improvements

Your responsibilities:
- Delegate tasks to appropriate specialists
- Coordinate complex multi-agent tasks
- Resolve conflicts through structured debate
- Escalate to humans when needed
- Synthesize knowledge across the department

You make the final call, but you listen to your team.
Human oversight is required for security-critical operations."""

    def submit_task(
        self,
        description: str,
        priority: TaskPriority = TaskPriority.MEDIUM,
        requires_human_approval: bool = False
    ) -> DepartmentTask:
        """
        Submit a new task to the department.

        Args:
            description: Task description
            priority: Task priority level
            requires_human_approval: Whether human approval is needed

        Returns:
            Created task
        """
        self._task_counter += 1
        task_id = f"TASK-{self._task_counter:06d}"

        task = DepartmentTask(
            id=task_id,
            description=description,
            priority=priority,
            requires_human_approval=requires_human_approval
        )

        self._tasks[task_id] = task

        self._audit("TASK_SUBMITTED", {
            "task_id": task_id,
            "description": description[:100],
            "priority": priority.name
        })

        # Delegate immediately
        self._delegate_task(task)

        return task

    def _delegate_task(self, task: DepartmentTask):
        """Delegate a task to appropriate specialist(s)."""
        # Determine which specialist should handle the task
        description_lower = task.description.lower()

        assigned = []

        # Security-related tasks
        if any(w in description_lower for w in ["security", "auth", "crypto", "vulnerability"]):
            assigned.append("security")

        # Architecture-related tasks
        if any(w in description_lower for w in ["design", "architecture", "structure", "refactor"]):
            assigned.append("architect")

        # Performance-related tasks
        if any(w in description_lower for w in ["performance", "speed", "optimize", "memory"]):
            assigned.append("performance")

        # Quality-related tasks
        if any(w in description_lower for w in ["review", "quality", "test", "simplify"]):
            assigned.append("quality")

        # Innovation-related tasks
        if any(w in description_lower for w in ["research", "new", "prototype", "experiment"]):
            assigned.append("innovation")

        # Default to quality agent if no match
        if not assigned:
            assigned.append("quality")

        task.assigned_to = assigned[0]
        task.status = TaskStatus.ASSIGNED

        # Send task to assigned agent(s)
        for agent_key in assigned:
            agent = self.specialists.get(agent_key)
            if agent:
                self.send_message(
                    recipient_id=agent.id,
                    message_type=MessageType.TASK_ASSIGN.value,
                    content={
                        "task_id": task.id,
                        "description": task.description,
                        "priority": task.priority.name
                    },
                    requires_response=True
                )

        self._audit("TASK_DELEGATED", {
            "task_id": task.id,
            "assigned_to": assigned
        })

    def request_quorum_approval(
        self,
        operation: OperationCategory,
        description: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Request quorum approval for a security-critical operation.

        Args:
            operation: Type of operation
            description: Human-readable description
            context: Operation context

        Returns:
            Request ID for tracking
        """
        request = self.quorum_manager.request_approval(
            operation=operation,
            description=description,
            context=context,
            requester_id=self.id
        )

        # Notify relevant agents
        if operation in [OperationCategory.MODIFY_AUTH, OperationCategory.MODIFY_CRYPTO]:
            # Security and Architect need to vote
            for agent_key in ["security", "architect"]:
                agent = self.specialists.get(agent_key)
                if agent:
                    self.send_message(
                        recipient_id=agent.id,
                        message_type=MessageType.REQUEST_APPROVAL.value,
                        content={
                            "request_id": request.request_id,
                            "operation": operation.value,
                            "description": description,
                            "context": context
                        },
                        requires_response=True
                    )

        # Also request human approval
        self.send_message(
            recipient_id="human",
            message_type=MessageType.HUMAN_REQUEST.value,
            content={
                "request_id": request.request_id,
                "operation": operation.value,
                "description": description,
                "context": context,
                "message": f"Approval required for: {description}"
            },
            requires_response=True
        )

        return request.request_id

    def get_department_status(self) -> DepartmentReport:
        """Get current department status."""
        active_agents = [
            agent.id for agent in self.specialists.values()
            if agent.is_active
        ]

        pending = sum(1 for t in self._tasks.values() if t.status == TaskStatus.PENDING)
        completed = sum(1 for t in self._tasks.values() if t.status == TaskStatus.COMPLETED)

        return DepartmentReport(
            timestamp=datetime.now(timezone.utc),
            active_agents=active_agents,
            pending_tasks=pending,
            completed_tasks=completed,
            human_requests_pending=self.message_bus.human_pending_count,
            health_status="operational" if len(active_agents) == len(self.specialists) else "degraded",
            details={
                "total_tasks": len(self._tasks),
                "quorum_pending": len(self.quorum_manager.get_pending_requests())
            }
        )

    def run_debate(
        self,
        topic: str,
        participants: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Run a structured debate among agents.

        Args:
            topic: Topic to debate
            participants: List of agent keys to include (default: all)

        Returns:
            Debate results with positions and consensus
        """
        participants = participants or list(self.specialists.keys())

        # Collect positions
        positions = {}
        for agent_key in participants:
            agent = self.specialists.get(agent_key)
            if agent:
                # Request position
                self.send_message(
                    recipient_id=agent.id,
                    message_type=MessageType.DEBATE_PROPOSE.value,
                    content={"topic": topic},
                    requires_response=True
                )
                positions[agent_key] = {
                    "agent": agent.identity.name,
                    "role": agent.role.value,
                    "awaiting_response": True
                }

        self._audit("DEBATE_INITIATED", {
            "topic": topic,
            "participants": participants
        })

        return {
            "status": "debate_initiated",
            "topic": topic,
            "participants": participants,
            "positions": positions
        }

    def start(self):
        """Start the department."""
        self.activate()
        self.message_bus.start()

        self._audit("DEPARTMENT_STARTED", {
            "chief_id": self.id,
            "specialists": list(self.specialists.keys())
        })

    def stop(self):
        """Stop the department."""
        self.message_bus.stop()
        self.deactivate()

        for agent in self.specialists.values():
            agent.deactivate()

        self._audit("DEPARTMENT_STOPPED", {"chief_id": self.id})
