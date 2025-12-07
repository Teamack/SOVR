"""
Agent Communication Protocol for the AI Development Department.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Any, Callable
from collections import defaultdict
import threading
import queue

from .agents import Agent, AgentMessage, Clearance


class MessageType(Enum):
    """Standard message types for inter-agent communication."""
    # Task messages
    TASK_ASSIGN = "task_assign"
    TASK_RESULT = "task_result"
    TASK_UPDATE = "task_update"

    # Request messages
    REQUEST_REVIEW = "request_review"
    REQUEST_APPROVAL = "request_approval"
    REQUEST_INFO = "request_info"

    # Response messages
    RESPONSE_REVIEW = "response_review"
    RESPONSE_APPROVAL = "response_approval"
    RESPONSE_INFO = "response_info"

    # Notification messages
    NOTIFY_STATUS = "notify_status"
    NOTIFY_ALERT = "notify_alert"
    NOTIFY_COMPLETE = "notify_complete"

    # Debate messages
    DEBATE_PROPOSE = "debate_propose"
    DEBATE_CRITIQUE = "debate_critique"
    DEBATE_CONSENSUS = "debate_consensus"

    # Human interaction
    HUMAN_REQUEST = "human_request"
    HUMAN_RESPONSE = "human_response"


@dataclass
class MessageRoute:
    """Defines a message routing rule."""
    source_pattern: str      # Agent ID pattern (supports *)
    dest_pattern: str        # Agent ID pattern (supports *)
    message_type: Optional[MessageType] = None
    require_clearance: Optional[Clearance] = None
    handler: Optional[Callable] = None


class MessageBus:
    """
    Central message bus for inter-agent communication.

    Features:
    - Asynchronous message delivery
    - Clearance-based filtering
    - Message routing
    - Audit logging
    - Human escalation support
    """

    def __init__(self, audit_callback: Optional[Callable] = None):
        """
        Initialize message bus.

        Args:
            audit_callback: Function to log messages to audit trail
        """
        self._agents: Dict[str, Agent] = {}
        self._message_queue: queue.Queue = queue.Queue()
        self._human_queue: queue.Queue = queue.Queue()
        self._routes: List[MessageRoute] = []
        self._audit = audit_callback or (lambda *args: None)
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._message_handlers: Dict[str, List[Callable]] = defaultdict(list)

    def register_agent(self, agent: Agent):
        """Register an agent with the message bus."""
        self._agents[agent.id] = agent
        self._audit("AGENT_REGISTERED", {
            "agent_id": agent.id,
            "role": agent.role.value,
            "clearance": agent.clearance.value
        })

    def unregister_agent(self, agent_id: str):
        """Unregister an agent from the message bus."""
        if agent_id in self._agents:
            del self._agents[agent_id]
            self._audit("AGENT_UNREGISTERED", {"agent_id": agent_id})

    def add_route(self, route: MessageRoute):
        """Add a routing rule."""
        self._routes.append(route)

    def add_handler(self, message_type: str, handler: Callable):
        """Add a message type handler."""
        self._message_handlers[message_type].append(handler)

    def send(self, message: AgentMessage) -> bool:
        """
        Send a message through the bus.

        Args:
            message: Message to send

        Returns:
            True if message was queued successfully
        """
        # Check if recipient exists or is human
        if message.recipient_id != "human" and message.recipient_id not in self._agents:
            self._audit("MESSAGE_REJECTED", {
                "reason": "unknown_recipient",
                "recipient": message.recipient_id
            })
            return False

        # Check clearance for downgrade
        if message.recipient_id in self._agents:
            recipient = self._agents[message.recipient_id]
            if message.clearance > recipient.clearance:
                # Sanitize message for lower clearance
                message = self._sanitize_message(message, recipient.clearance)

        # Queue for delivery
        self._message_queue.put(message)

        self._audit("MESSAGE_QUEUED", {
            "message_id": message.id,
            "from": message.sender_id,
            "to": message.recipient_id,
            "type": message.message_type
        })

        return True

    def _sanitize_message(self, message: AgentMessage, target_clearance: Clearance) -> AgentMessage:
        """
        Sanitize a message for lower clearance recipient.

        Removes or redacts classified content.
        """
        # Create a copy with lower clearance
        sanitized_content = {}
        for key, value in message.content.items():
            if isinstance(value, str) and len(value) > 100:
                sanitized_content[key] = "[REDACTED - Clearance Required]"
            else:
                sanitized_content[key] = value

        return AgentMessage(
            id=message.id,
            sender_id=message.sender_id,
            recipient_id=message.recipient_id,
            message_type=message.message_type,
            content=sanitized_content,
            clearance=target_clearance,
            timestamp=message.timestamp,
            requires_response=message.requires_response,
            in_reply_to=message.in_reply_to
        )

    def send_to_human(self, message: AgentMessage):
        """Queue a message for human attention."""
        self._human_queue.put(message)
        self._audit("MESSAGE_TO_HUMAN", {
            "message_id": message.id,
            "from": message.sender_id,
            "type": message.message_type
        })

    def get_human_messages(self) -> List[AgentMessage]:
        """Get all pending messages for human attention."""
        messages = []
        while not self._human_queue.empty():
            try:
                messages.append(self._human_queue.get_nowait())
            except queue.Empty:
                break
        return messages

    def process_messages(self):
        """Process all queued messages."""
        processed = 0

        while not self._message_queue.empty():
            try:
                message = self._message_queue.get_nowait()

                # Route to human
                if message.recipient_id == "human":
                    self.send_to_human(message)
                    processed += 1
                    continue

                # Deliver to agent
                recipient = self._agents.get(message.recipient_id)
                if recipient:
                    recipient.receive_message(message)
                    processed += 1

                    # Call type handlers
                    for handler in self._message_handlers.get(message.message_type, []):
                        try:
                            handler(message)
                        except Exception as e:
                            self._audit("HANDLER_ERROR", {
                                "message_id": message.id,
                                "error": str(e)
                            })

                    self._audit("MESSAGE_DELIVERED", {
                        "message_id": message.id,
                        "to": message.recipient_id
                    })

            except queue.Empty:
                break

        return processed

    def collect_outgoing(self):
        """Collect outgoing messages from all agents."""
        for agent in self._agents.values():
            for message in agent.get_pending_messages():
                self.send(message)

    def start(self):
        """Start the message bus processing thread."""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop the message bus."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
            # Don't block if thread doesn't stop - it's a daemon thread

    def _run_loop(self):
        """Background message processing loop."""
        import time

        while self._running:
            self.collect_outgoing()
            self.process_messages()
            time.sleep(0.1)  # 100ms polling interval

    def broadcast(
        self,
        sender_id: str,
        message_type: str,
        content: Dict[str, Any],
        clearance: Clearance = Clearance.UNCLASSIFIED
    ) -> int:
        """
        Broadcast a message to all agents.

        Args:
            sender_id: Sender agent ID
            message_type: Type of message
            content: Message content
            clearance: Message clearance level

        Returns:
            Number of agents messaged
        """
        count = 0
        for agent_id, agent in self._agents.items():
            if agent_id == sender_id:
                continue

            message = AgentMessage(
                id=f"broadcast_{sender_id}_{agent_id}_{datetime.now(timezone.utc).timestamp()}",
                sender_id=sender_id,
                recipient_id=agent_id,
                message_type=message_type,
                content=content,
                clearance=clearance
            )

            if self.send(message):
                count += 1

        return count

    @property
    def agent_count(self) -> int:
        """Number of registered agents."""
        return len(self._agents)

    @property
    def pending_count(self) -> int:
        """Number of pending messages."""
        return self._message_queue.qsize()

    @property
    def human_pending_count(self) -> int:
        """Number of messages waiting for human attention."""
        return self._human_queue.qsize()
