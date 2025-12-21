"""
SOVR Application Package - v1.0.0

Core Components:
    - ForgeAgent: Patch generation and application engine
    - ProjectMemory: Multi-layer memory system with semantic search
    - LLMSession: Unified LLM abstraction (Claude, GPT, Mistral, Ollama)
    - ExecutionSimulator: Sandbox testing before patch application
    - CodebaseIndexer: AST-based semantic code indexing
    - ContextBuilder: Prompt context assembly

Optional Analyzers (lazy-loaded):
    - OracleAnalyzer: Static analysis and health monitoring
    - TemporalIntelligence: Git history and bug prediction
    - ImpactAnalyzer: Change impact assessment
"""

from app.forge_agent import ForgeAgent
from app.project_memory import ProjectMemory
from app.LLM_caller import LLMCaller, LLMSession
from app.patch_parser import PatchParser, PatchSet
from app.execution_simulator import ExecutionSimulator, SimulationResult
from app.codebase_indexer import CodebaseIndexer
from app.context_builder import ContextBuilder

# Lazy imports for optional analyzers
def get_oracle_analyzer():
    from app.oracle_analyzer import OracleAnalyzer
    return OracleAnalyzer

def get_temporal_intelligence():
    from app.temporal_inteligence import TemporalIntelligence
    return TemporalIntelligence

def get_impact_analyzer():
    from app.impact_analyzer import ImpactAnalyzer
    return ImpactAnalyzer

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
    # Lazy loaders for optional analyzers
    "get_oracle_analyzer",
    "get_temporal_intelligence",
    "get_impact_analyzer",
]

__version__ = "1.0.0"
