# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

SOVR (Self-Optimizing Versioning Repository) is an AI-powered development agent that generates, simulates, validates, and applies code patches to itself and other projects. It features a multi-layer memory system, temporal intelligence (git history analysis), proactive health monitoring (Oracle), and execution simulation.

## Architecture

### Core Processing Pipeline

The system follows a multi-stage pipeline for handling development requests:

```
User Request
    ↓
DevAgentCoordinator (dev_agent_coordinator.py)
    ↓
ForgeAgent (app/forge_agent.py)
    ↓
[Context Building] → LLM Call → [Patch Parsing]
    ↓
ExecutionSimulator (app/execution_simulator.py)
    ↓
[Apply Patches if safe] → ProjectMemory logging
```

### Key Components

1. **DevAgentCoordinator** (`dev_agent_coordinator.py`):
   - Top-level orchestrator
   - Supports both single-node and cluster modes (A/B/C architecture)
   - Integrates with MemoryGrid for context
   - Never calls LLMs directly

2. **ForgeAgent** (`app/forge_agent.py`):
   - Hardened patch generation and application engine
   - Builds contextual prompts from multiple sources
   - Uses LLMSession abstraction (never direct API calls)
   - Integrates Temporal, Oracle, and Impact analyzers
   - Validates patches via ExecutionSimulator before applying

3. **LLM Abstraction** (`app/LLM_caller.py`):
   - Unified interface for Claude, GPT, Mistral, and local LLMs
   - Environment-aware via `.env` file
   - Supports: `claude`, `gpt`, `mistral`, `local` (Ollama)

4. **ExecutionSimulator** (`app/execution_simulator.py`):
   - Creates isolated sandbox copies of the project
   - Applies patches safely in sandbox
   - Runs test suites (pytest, unittest, fallback import-sweep)
   - Cross-platform (Windows + Linux)
   - Never touches original project files

5. **ProjectMemory** (`app/project_memory.py`):
   - Multi-layer memory fabric with append-only event log
   - Hash-chained JSONL event history under `.devforge/events/`
   - Tracks patterns, decisions, corrections, and outcomes
   - PII-scrubbing and path-safety built-in
   - **Semantic search** via TF-IDF indexer for related past events
   - **Episode persistence** with fast-load index for startup optimization
   - **Indexed queries** for file_path and error_class lookups
   - **Adaptive temporal decay** with per-file learning

6. **MemoryGrid** (`app/memory/memory_grid.py`):
   - Unified memory surface combining ProjectMemory with hotspot tracking
   - Provides agent context including risk scores, decisions, and preferences
   - Integrates semantic search results into agent context

7. **SemanticIndexer** (`app/memory/semantic_indexer.py`):
   - TF-IDF based semantic search (no external dependencies)
   - Code-aware tokenization (splits underscore identifiers)
   - Persistent index with atomic writes
   - Interface: `index_code()`, `search()`, `save()`, `load()`

### Nuclear Features (Advanced)

8. **TemporalIntelligence** (`app/temporal_inteligence.py`):
   - Git history timeline analysis
   - Predicts bugs based on historical patterns
   - Understands why/when/who for every line of code

9. **OracleAnalyzer** (`app/oracle_analyzer.py`):
   - Proactive background analysis
   - Health scoring (0-100)
   - Auto-detects security issues, performance bottlenecks, code smells

10. **ImpactAnalyzer** (`app/impact_analyzer.py`):
    - Maps code changes to business outcomes
    - Calculates file risk scores based on dependencies, temporal churn, and oracle issues
    - Generates deployment strategies

11. **ExpertAssistant** (`app/expert_assistant.py`):
    - Zero-context onboarding guide generation
    - Architectural context extraction
    - Common pitfalls database

12. **DebateOrchestrator** (`debate_orchestrator.py`):
    - Multi-agent debate system with personas
    - Personas include: Architect, Safety Officer, Performance Engineer, Minimalist, Innovator
    - Structured rounds of proposals and critiques

### Patch System

- **PatchParser** (`app/patch_parser.py`): Extracts structured patch blocks from LLM output
  - Format: `#PATCH file=path/to/file.py` followed by content
  - Path sanitization and security checks
  - No code execution, strictly text parsing

- **Patcher** (`patcher.py`): Filesystem patch applier
  - Operations: append, insert_at_top, replace, insert_before, insert_after, delete_block
  - Fuzzy matching for robustness
  - Syntax validation for Python files
  - Atomic writes with rollback on failure

## Development Commands

### Running SOVR

**Basic Mode:**
```bash
python dev_agent_coordinator.py <task description>
python dev_agent_coordinator.py --root . "Refactor ForgeAgent error handling"
```

**Interactive Mode:**
```bash
python app/__main__.py
# or
python -m app
```

**Cluster Mode (A/B/C):**
```bash
python dev_agent_coordinator.py --cluster "Add authentication"
```

### Testing

The system uses the ExecutionSimulator for testing patches. Tests are discovered and run automatically:
- pytest (primary)
- unittest (fallback)
- Import sweep (minimal fallback)

To test nuclear features:
```bash
python app/test_nuclear_arsenal.py
```

### Code Indexing

Rebuild the codebase index:
```bash
# Via coordinator
python dev_agent_coordinator.py reindex

# Directly
python app/codebase_indexer.py
```

### Memory Management

Interact with project memory:
```bash
python app/memory_cli.py
```

**CLI Commands:**
```bash
# View semantic index statistics
python app/memory_cli.py semantic-stats

# Learn optimal decay for a file based on episode patterns
python app/memory_cli.py decay --file app/forge_agent.py --learn

# Manually set decay half-life (minutes)
python app/memory_cli.py decay --file app/forge_agent.py --set 30

# Show current decay settings
python app/memory_cli.py decay --file app/forge_agent.py
```

View memory state in `.devforge/`:
- `memory.json` - Patterns, decisions, corrections
- `decisions.json` - Architectural decisions
- `corrections.json` - Common mistakes and fixes
- `events/YYYY-MM.jsonl` - Hash-chained event log
- `episodes/episodes_index.json` - Fast-load episode index
- `semantic_cache/semantic_index.json` - TF-IDF search index

## Environment Configuration

Create a `.env` file in the project root with:

```bash
# LLM API Keys
ANTHROPIC_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
MISTRAL_API_KEY=your_key_here
MISTRAL_AGENT_ID=your_agent_id_here
```

The system uses `python-dotenv` to load these automatically. If not installed, falls back to system environment variables.

## Critical Design Constraints

1. **No Direct LLM Calls**: All LLM interactions MUST go through `LLMSession` in `app/LLM_caller.py`

2. **Quiet Mode Safety**: All components support `quiet=True` for cluster node operations (A/B/C). Never use `print()` when `quiet=True`, use conditional logging.

3. **Path Safety**:
   - All paths are resolved and sanitized
   - No path traversal (`..`, `~`, `//`, `\\`, null bytes)
   - All operations are root-scoped to project_root

4. **Atomic Operations**:
   - Patches are simulated before application
   - Sandbox execution prevents corruption
   - Rollback on any failure

5. **Memory Integrity**:
   - Event logs are append-only with hash chains
   - No in-place modifications of history
   - PII scrubbing for sensitive fields

6. **Cluster Architecture**:
   - Node A and Node B are mirror agents producing independent proposals
   - Node C is the arbiter deciding which patch set to apply
   - Graceful fallback to single-node if cluster unavailable

## File Organization

```
SOVR/
├── app/                          # Core application package
│   ├── __main__.py              # Entry point
│   ├── forge_agent.py           # Patch generation engine
│   ├── LLM_caller.py            # LLM abstraction layer
│   ├── codebase_indexer.py      # AST-based code indexing
│   ├── context_builder.py       # Prompt context assembly
│   ├── patch_parser.py          # Patch block extraction
│   ├── execution_simulator.py   # Sandbox testing
│   ├── project_memory.py        # Multi-layer memory system
│   ├── temporal_inteligence.py  # Git history analysis
│   ├── oracle_analyzer.py       # Proactive health monitoring
│   ├── impact_analyzer.py       # Business impact assessment
│   ├── expert_assistant.py      # Onboarding guide generation
│   ├── memory/
│   │   ├── memory_grid.py       # Unified memory surface
│   │   ├── semantic_indexer.py  # TF-IDF semantic search
│   │   └── __init__.py
│   └── debate_personas/         # Multi-agent debate system
│       ├── base_persona.py
│       ├── architect.py
│       ├── safety_officer.py
│       ├── performance_engineer.py
│       ├── minimalist.py
│       └── innovator.py
├── dev_agent_coordinator.py     # Top-level orchestrator
├── patcher.py                   # Filesystem patch applier
├── debate_orchestrator.py       # Debate coordination
├── dev_nuclear.py               # Node B (mirror agent)
├── nuclear_dev.py               # Node C (arbiter)
├── .devforge/                   # Project memory storage
│   ├── memory.json
│   ├── decisions.json
│   ├── corrections.json
│   ├── events/                  # Event logs by month
│   ├── episodes/                # Episode persistence index
│   ├── semantic_cache/          # TF-IDF search index
│   └── oracle_cache/            # Oracle analysis cache
└── docs/                        # Documentation
    ├── README_NUCLEAR.md
    └── MIGRATION_GUIDE.md
```

## Common Patterns

### Adding a New Analyzer

1. Create file in `app/` following naming: `*_analyzer.py`
2. Implement with project_root parameter and quiet mode support
3. Integrate into ForgeAgent's context building (around line 160-212)
4. Add to ExecutionSimulator constructor for simulation integration
5. Update ProjectMemory to log new analyzer results

### Adding a New Debate Persona

1. Create file in `app/debate_personas/`
2. Extend BasePersona with specific goals and biases
3. Implement system prompt and messaging methods
4. Register in debate_orchestrator.py

### Extending LLM Support

1. Add provider logic to `app/LLM_caller.py`
2. Add environment variable handling
3. Implement `_call_<provider>()` method
4. Update provider dispatch in `generate_patches()`

## Claude Code Extension

SOVR includes a passive learning extension for Claude Code that makes it smarter over time:

### Components
- **MCP Server** (`sovr_mcp_server.py`): Exposes learned patterns as MCP resources
- **Observer** (`app/claude_code_observer.py`): Watches tool calls and extracts patterns
- **Adapter** (`app/claude_code_adapter.py`): Lightweight interface (~512MB footprint)

### Installation
```bash
python install_claude_code_extension.py
```

### Usage
```bash
/sovr summary       # Project overview
/sovr patterns      # View learned patterns
/sovr query <term>  # Search patterns
```

See: `docs/CLAUDE_CODE_EXTENSION_QUICKSTART.md`

## Version Information

- **Current Version**: v0.1.0 (Model-3)
- **Status**: AI Development Department Core
- **Python Requirement**: >= 3.11
- **Key Dependencies**: anthropic, openai, rich
- **Platforms**: Windows, macOS, Linux

## Operational Notes

- The system is designed to self-modify safely
- All nuclear features are optional and fail gracefully if unavailable
- Cluster mode (A/B/C) is future-ready but requires dev_nuclear.py and nuclear_dev.py to be fully implemented
- Memory grows over time; periodic cleanup of old event logs may be needed
- Sandbox operations can be memory-intensive (peak ~300MB during simulation)

## Enterprise Evolution Vision

SOVR is evolving from a development tool into a new software category: **AI Development Department (ADD)**.

An ADD is a persistent, AI-staffed organizational unit that:
- Performs software development under human direction
- Accumulates institutional knowledge across projects
- Operates continuously (24/7 without human presence)
- Maintains full accountability through audit trails
- Learns from every interaction

### Target Capabilities
1. **OS-Level Integration**: Evolve into a standalone development environment or deep OS integration
2. **Defense/Government Ready**: Meet FedRAMP, NIST 800-171, CMMC, and FIPS 140-3 requirements
3. **Local-First Learning**: On-device AI capabilities without cloud dependency
4. **Human-AI Department**: True collaborative intelligence with institutional memory

### Active Debates
Strategic decisions are made through the multi-agent debate system. See `.claude/debates/` for active proposals:
- `SOVR_ENTERPRISE_EVOLUTION.md` - Core architecture and security requirements

### Security Principles
- Air-gap capable by default
- Zero-trust architecture
- Hardware security module (HSM) integration path
- Full audit trail with tamper-evident logging
- FIPS-validated cryptography

### Learning Core Goals
- Local LLM inference (<100ms latency)
- On-device model fine-tuning with differential privacy
- Federated learning for org-wide knowledge without centralization
- Institutional memory that survives personnel changes

---

*Built by Teamack - SOVR v0.1.0 - The AI Development Department*
