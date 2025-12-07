"""
SOVR-Core AI Development Department

The AI Development Department (ADD) is a new software category that provides:
- Persistent, AI-staffed organizational unit
- Role-based specialist agents
- Human oversight integration
- Institutional knowledge accumulation
- Full accountability through audit trails

Architecture:
    Chief Development AI (CDA)
    ├── Security Team (Safety Officer)
    ├── Architecture Team (Architect)
    ├── Performance Team (Performance Engineer)
    ├── Quality Team (Minimalist/Reviewer)
    └── Innovation Team (Innovator)
"""

from .agents import Agent, AgentRole, AgentMessage, Clearance
from .chief import ChiefDevelopmentAI
from .protocol import MessageBus, MessageType

__all__ = [
    "Agent",
    "AgentRole",
    "AgentMessage",
    "Clearance",
    "ChiefDevelopmentAI",
    "MessageBus",
    "MessageType",
]
