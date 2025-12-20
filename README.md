# SOVR - Self-Optimizing Versioning Repository

An AI-powered development agent that generates, simulates, validates, and applies code patches. Features multi-layer memory, temporal intelligence, proactive health monitoring, and execution simulation.

## Features

- **ForgeAgent** - LLM-powered patch generation with context from codebase, history, and memory
- **Execution Simulator** - Sandbox testing before any changes touch your code
- **Project Memory** - Semantic search, episode persistence, adaptive decay
- **Temporal Intelligence** - Git history analysis and bug prediction
- **Oracle Analyzer** - Proactive health scoring and issue detection
- **Impact Analyzer** - Risk assessment based on dependencies and churn
- **Multi-Agent Debate** - Architectural decisions through structured debate
- **Claude Code Extension** - Passive learning extension that makes Claude Code smarter over time

## Quick Start

```bash
# Install
pip install -e .

# Run interactive mode (with awesome startup!)
python -m app

# Try different themes
python -m app --theme hacker
python -m app --theme cyber
python -m app --theme random

# Run with a task
python dev_agent_coordinator.py "Add error handling to ForgeAgent"

# Run in cluster mode (A/B/C architecture)
python dev_agent_coordinator.py --cluster "Refactor authentication"
```

### 🎨 Startup Themes

SOVR now has awesome visual themes for terminal startup:
- **Hacker** - Matrix-style green with cascading effects
- **Cyber** - Futuristic cyan with neural references
- **Retro** - 80s magenta with vintage vibes
- **Neon** - Vibrant randomized colors
- **Minimal** - Clean and professional
- **Random** - Surprise me!

See [Startup Themes Guide](STARTUP_THEMES.md) for details.

## Claude Code Extension (NEW!)

SOVR can now act as a **passive learning extension** for Claude Code, learning from your development patterns and injecting relevant context automatically:

```bash
# Install the extension
python install_claude_code_extension.py

# Start Claude Code - SOVR learns from every action
claude-code

# Query learned patterns explicitly
/sovr summary
/sovr patterns
/sovr query error handling
```

**What it does:**
- Watches Claude Code work passively (no interference)
- Learns code patterns, conventions, and fixes
- Injects relevant context via MCP resources
- Remembers architectural decisions
- Finds similar past fixes automatically

**See:** [Claude Code Integration Guide](CLAUDE_CODE_EXTENSION_QUICKSTART.md)

## Configuration

Create a `.env` file:

```bash
ANTHROPIC_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here      # optional
MISTRAL_API_KEY=your_key_here     # optional
```

## Architecture

```
User Request
    ↓
DevAgentCoordinator
    ↓
ForgeAgent → [Context Building] → LLM → [Patch Parsing]
    ↓
ExecutionSimulator (sandbox validation)
    ↓
[Apply if safe] → ProjectMemory logging
```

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

Memory is stored in `.devforge/`:
- `events/` - Hash-chained event logs
- `episodes/` - Fast-load episode index
- `semantic_cache/` - TF-IDF search index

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
└── debate_orchestrator.py       # Multi-agent debate
```

## Safety

- All patches simulated in sandbox before application
- Atomic writes with rollback on failure
- Hash-chained audit logs
- PII scrubbing on sensitive fields
- No direct LLM API calls (all through abstraction layer)

## Documentation

- [Startup Themes Guide](STARTUP_THEMES.md) **← NEW!**
- [Claude Code Extension - Quick Start](CLAUDE_CODE_EXTENSION_QUICKSTART.md) **← NEW!**
- [Claude Code Extension - Full Guide](.claude/CLAUDE_CODE_INTEGRATION.md) **← NEW!**
- [Nuclear Features Guide](docs/README_NUCLEAR.md)
- [Migration Guide](docs/MIGRATION_GUIDE.md)
- [Claude Code Instructions](.claude/CLAUDE.md)

## Requirements

- Python >= 3.11
- API key for at least one LLM provider

## License

MIT License - see [LICENSE](LICENSE)

## Contributing

Contributions welcome. Priority areas:
- Additional analyzers
- More LLM providers
- IDE integrations
- Enhanced pattern learning

---

*Built by Teamack*
