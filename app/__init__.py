"""
SOVR Application Package

This package contains the core components of the SOVR (Self-Optimizing Versioning Repository)
AI-powered development agent.

Core Components:
    - ForgeAgent: Patch generation and application engine
    - ProjectMemory: Multi-layer memory system
    - LLMCaller/LLMSession: LLM abstraction layer
    - CodebaseIndexer: Semantic code indexing
    - ExecutionSimulator: Sandbox testing
    - OracleAnalyzer: Static analysis and health monitoring
    - TemporalIntelligence: Git history and bug prediction
    - ImpactAnalyzer: Change impact assessment
    - SelfHealingEngine: Auto-fix and optimization
    - AgentManager: Centralized agent coordination
"""

from app.forge_agent import ForgeAgent
from app.project_memory import ProjectMemory
from app.LLM_caller import LLMCaller, LLMSession
from app.patch_parser import PatchParser, PatchSet
from app.execution_simulator import ExecutionSimulator, SimulationResult
from app.codebase_indexer import CodebaseIndexer
from app.context_builder import ContextBuilder
from app.oracle_analyzer import OracleAnalyzer
from app.temporal_inteligence import TemporalIntelligence
from app.impact_analyzer import ImpactAnalyzer
from app.self_healing import SelfHealingEngine
from app.agent_callbacks import AgentManager, CallbackMixin, EventType

__all__ = [
    # Core
    "ForgeAgent",
    "ProjectMemory",
    "LLMCaller",
    "LLMSession",
    "PatchParser",
    "PatchSet",
    "ExecutionSimulator",
    "SimulationResult",
    "CodebaseIndexer",
    "ContextBuilder",
    # Analyzers
    "OracleAnalyzer",
    "TemporalIntelligence",
    "ImpactAnalyzer",
    # Self-healing
    "SelfHealingEngine",
    # Agent management
    "AgentManager",
    "CallbackMixin",
    "EventType",
]

__version__ = "0.1.0"
