# SOVR - Self-Optimizing Versioning Repository

<div align="center">

![SOVR Logo](resources/icons/SOVR__LOGO.png)

**The AI Development Department That Learns**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.1.0-orange.svg)]()

*A local-first, constitutional AI system that generates, simulates, validates, and applies code patches with institutional memory.*

</div>

---

## What is SOVR?

SOVR is more than a development tool—it's an **AI Development Department (ADD)**. A persistent, AI-staffed organizational unit that:

- **Performs software development** under human direction
- **Accumulates institutional knowledge** across every interaction
- **Operates continuously** with full accountability through audit trails
- **Learns exponentially**—context quality compounds with usage, not just stored

### Core Principle

> **Learning > Thinking.** Current AI systems "think" about each request in isolation. SOVR **learns**—building context that compounds exponentially, making each interaction better than the last.

---

## Features

### Core Engine

| Component | Description |
|-----------|-------------|
| **ForgeAgent** | LLM-powered patch generation with context from codebase, history, and memory |
| **Execution Simulator** | Sandbox testing—patches are validated before touching your code |
| **Project Memory** | Semantic search, episode persistence, adaptive decay learning |
| **Constitutional Firewall** | Hardcoded PII scrubbing and unsafe code prevention |

### Intelligence Layer

| Component | Description |
|-----------|-------------|
| **Temporal Intelligence** | Git history analysis and predictive bug detection |
| **Oracle Analyzer** | Proactive health scoring (0-100) and issue detection |
| **Impact Analyzer** | Risk assessment based on dependencies and code churn |
| **Multi-Agent Debate** | Architectural decisions through structured persona debates |

### Learning Extension

| Component | Description |
|-----------|-------------|
| **Claude Code Integration** | Passive learning extension that makes Claude Code smarter over time |
| **MCP Server** | Exposes learned patterns as Model Context Protocol resources |
| **Pattern Recognition** | Learns from every read, write, edit, and command |

---

## Quick Start

### Installation

```bash
# Clone and install
git clone https://github.com/your-username/SOVR.git
cd SOVR
pip install -e .
```

### Run Interactive Mode

```bash
# Launch with startup themes
python -m app

# Try different visual themes
python -m app --theme hacker    # Matrix-style green
python -m app --theme cyber     # Futuristic cyan
python -m app --theme retro     # 80s magenta
python -m app --theme neon      # Vibrant colors
python -m app --theme minimal   # Clean professional
python -m app --theme random    # Surprise me!
```

### Run with a Task

```bash
# Single task
python dev_agent_coordinator.py "Add error handling to ForgeAgent"

# Cluster mode (A/B/C architecture with debate)
python dev_agent_coordinator.py --cluster "Refactor authentication"
```

---

## Architecture

```
User Request
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│              DevAgentCoordinator                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │   Node A    │  │   Node B    │  │   Node C    │          │
│  │  (Proposal) │  │  (Proposal) │  │  (Arbiter)  │          │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘          │
│         └────────────────┼────────────────┘                  │
│                          ▼                                   │
│                    ForgeAgent                                │
│         ┌────────────────┼────────────────┐                  │
│         ▼                ▼                ▼                  │
│   [Context Build]    [LLM Call]    [Patch Parse]            │
│         │                                 │                  │
│         ▼                                 ▼                  │
│   MemoryGrid      ExecutionSimulator (sandbox)              │
│   ProjectMemory   ────────────────────────┘                  │
│         │                                                    │
│         ▼                                                    │
│   [Apply if safe] → Event Log → Learning                    │
└─────────────────────────────────────────────────────────────┘
```

### Enterprise Architecture Layers

```
┌─────────────────────────────────────────────────────────────┐
│                    SOVR Enterprise Platform                  │
│                                                              │
│  Layer 4: User Interface (GUI/CLI/API/SDK)                  │
│  Layer 3: AI Development Department (Specialist Agents)     │
│  Layer 2: SOVR Plugins (LLM, Oracle, Debate, etc.)          │
│  Layer 1: SOVR Core - CERTIFIED (<5,000 lines)              │
│  Layer 0: Operating System                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Claude Code Extension

SOVR acts as a **passive learning extension** for Claude Code, learning from your development patterns and injecting relevant context automatically.

### Install the Extension

```bash
python install_claude_code_extension.py
```

### Usage

```bash
# Start Claude Code - SOVR learns from every action
claude-code

# Query learned patterns explicitly
/sovr summary       # Project overview
/sovr patterns      # View learned patterns
/sovr query <term>  # Search patterns
/sovr similar <err> # Find past fixes
```

### What It Learns

- **Code Patterns**: Error handling, type hints, logging, async/await
- **Edit Patterns**: Refactoring strategies, style preferences
- **Workflow Patterns**: Test-fix cycles, build procedures, git workflows
- **Architectural Knowledge**: Design decisions, trade-offs, conventions

See: [Claude Code Extension - Quick Start](docs/CLAUDE_CODE_EXTENSION_QUICKSTART.md)

---

## Constitutional Guarantees

SOVR enforces **hardcoded, non-bypassable** safety guarantees:

### Three Foundational Principles

| Principle | Guarantee |
|-----------|-----------|
| **PII Firewall** | No personal data ever reaches storage, embeddings, or outputs |
| **Safety Firewall** | No unsafe code patterns (eval, injection, etc.) generated |
| **Audit Trail** | Every constitutional decision cryptographically logged |

### Local-First

- Zero cloud dependencies for core functionality
- Works in air-gapped environments
- All learning happens on your machine

See: [Constitutional Guarantees](docs/CONSTITUTION.md)

---

## Memory System

SOVR maintains institutional memory across sessions:

```bash
# View semantic index stats
python app/memory_cli.py semantic-stats

# Learn optimal decay for a file
python app/memory_cli.py decay --file app/forge_agent.py --learn

# Interactive memory CLI
python app/memory_cli.py
```

### Memory Structure

```
.devforge/
├── events/           # Hash-chained event logs (append-only)
├── episodes/         # Fast-load episode index
├── semantic_cache/   # TF-IDF search index
├── memory.json       # Learned patterns
├── decisions.json    # Architectural decisions
└── corrections.json  # Error fixes
```

---

## Configuration

Create a `.env` file:

```bash
# LLM API Keys (at least one required)
ANTHROPIC_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here      # optional
MISTRAL_API_KEY=your_key_here     # optional
```

---

## Project Structure

```
SOVR/
├── app/
│   ├── forge_agent.py           # Patch generation engine
│   ├── LLM_caller.py            # LLM abstraction (Claude/GPT/Mistral/Local)
│   ├── execution_simulator.py   # Sandbox testing
│   ├── project_memory.py        # Multi-layer memory system
│   ├── temporal_inteligence.py  # Git history analysis
│   ├── oracle_analyzer.py       # Health monitoring
│   ├── impact_analyzer.py       # Risk assessment
│   └── memory/
│       ├── memory_grid.py       # Unified memory surface
│       └── semantic_indexer.py  # TF-IDF search
├── dev_agent_coordinator.py     # Main orchestrator
├── patcher.py                   # Filesystem patch applier
├── debate_orchestrator.py       # Multi-agent debate
├── sovr_mcp_server.py           # MCP server for Claude Code
└── docs/                        # Documentation
```

---

## Safety & Security

- All patches simulated in sandbox before application
- Atomic writes with rollback on failure
- Hash-chained audit logs (tamper-evident)
- PII scrubbing on all data flows
- No direct LLM API calls (abstraction layer enforced)
- Constitutional guarantees formally verifiable

---

## Documentation

| Document | Description |
|----------|-------------|
| [Claude Code Extension - Quick Start](docs/CLAUDE_CODE_EXTENSION_QUICKSTART.md) | Get started with the learning extension |
| [Claude Code Integration - Full Guide](.claude/CLAUDE_CODE_INTEGRATION.md) | Complete integration documentation |
| [Constitutional Guarantees](docs/CONSTITUTION.md) | Formal safety and privacy contract |
| [Architecture](.claude/ARCHITECTURE.md) | Technical specification |
| [Roadmap](.claude/ROADMAP.md) | Implementation timeline |
| [Claude.md](.claude/CLAUDE.md) | Instructions for Claude Code |

---

## Requirements

- **Python**: >= 3.11
- **API Key**: At least one LLM provider (Anthropic recommended)
- **Platform**: Windows, macOS, Linux

---

## Contributing

Contributions welcome. Priority areas:

- Additional analyzers
- More LLM providers
- IDE integrations
- Enhanced pattern learning
- Constitutional test cases

---

## License

MIT License - see [LICENSE](LICENSE)

---

<div align="center">

## Built by Teamack

![Teamack](docs/Teamack.png)

*SOVR v0.1.0 - The AI Development Department*

</div>
