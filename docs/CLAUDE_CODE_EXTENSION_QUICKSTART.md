# SOVR Learning Extension - Quick Start

<div align="center">

**Transform SOVR into a passive learning system that makes Claude Code smarter with every interaction.**

</div>

---

## Overview

The SOVR Learning Extension turns your development workflow into a learning opportunity. Every file read, edit made, and command run becomes knowledge that improves future interactions.

### What Was Built

| Component | Description |
|-----------|-------------|
| **MCP Server** | Exposes SOVR's learned patterns as MCP resources |
| **Lightweight Adapter** | Minimal footprint interface (~512MB vs 4GB for full SOVR) |
| **Observer** | Watches Claude Code's tool calls and extracts patterns |
| **Hooks** | Cross-platform hooks that trigger learning asynchronously |
| **Skill** | `/sovr` command for explicit pattern queries |

---

## Installation

### Automated (Recommended)

```bash
python install_claude_code_extension.py
```

This will:
- Configure the MCP server in `.claude/settings.local.json`
- Make scripts executable (Unix)
- Initialize memory directories
- Verify all components

### Manual

1. **Add MCP server to `.claude/settings.local.json`**:

   ```json
   {
     "mcpServers": {
       "sovr-learning": {
         "command": "python",
         "args": ["C:/path/to/sovr_mcp_server.py"],
         "env": {
           "PROJECT_ROOT": "C:/path/to/SOVR"
         }
       }
     }
   }
   ```

2. **Make scripts executable** (Unix):

   ```bash
   chmod +x .claude/hooks/post-tool.sh
   chmod +x .claude/skills/sovr.sh
   ```

3. **Initialize memory**:

   ```bash
   mkdir -p .devforge/events
   mkdir -p .devforge/claude_code_observations
   ```

---

## Usage

### Start Claude Code

```bash
claude-code
```

### Verify Integration

```
You: /mcp list
```

Should show `sovr-learning` in the list.

### Use the /sovr Skill

```
You: /sovr summary              # Project overview
You: /sovr patterns             # View learned patterns
You: /sovr query error handling # Search patterns
You: /sovr similar "KeyError in authenticate()"  # Find past fixes
```

### Automatic Learning

Just code normally. SOVR learns from:

| Action | What's Learned |
|--------|----------------|
| Files Claude reads | Context preferences |
| Code Claude writes | Code patterns |
| Edits Claude makes | Refactoring patterns |
| Commands Claude runs | Workflow patterns |
| Searches Claude performs | Navigation patterns |

---

## What Gets Learned

### Code Patterns
- Error handling (`try/except` styles)
- Type hints and annotations
- Logging approaches
- Docstring conventions
- Async/await usage

### Edit Patterns
- Refactoring strategies
- Error fix patterns
- Style preferences
- Import organization

### Workflow Patterns
- Test → Fix → Test cycles
- Build procedures
- Git workflows

### Architectural Knowledge
- Design decisions and rationale
- Trade-offs considered
- Project conventions
- Common pitfalls

---

## Architecture

```
Claude Code Session
       │
       ▼
   Tool Call (Read/Write/Edit/Bash)
       │
       ▼
 [post-tool hook]
       │
       ▼
 ClaudeCodeObserver
       │
       ▼
 LightweightSOVR
       │
       ▼
 ProjectMemory (.devforge/events/)
       │
       ▼
[Background: Pattern Extraction]
       │
       ▼
 MemoryGrid (.devforge/memory.json)
       │
       ▼
[Available via MCP Resources]
       │
       ▼
Claude queries patterns → Context-aware generation
```

---

## Memory Structure

```
.devforge/
├── events/                      # Raw event logs
│   └── 2025-01.jsonl
├── claude_code_observations/    # Hook observations
│   └── 2025-01-15.jsonl
├── memory.json                  # Learned patterns
├── decisions.json               # Architectural decisions
├── corrections.json             # Error fixes
└── semantic_cache/              # Fast search index
    └── semantic_index.json
```

---

## Configuration

Edit `.claude/sovr-settings.json`:

```json
{
  "learning_enabled": true,
  "inject_context_automatically": true,
  "constitutional_mode": "strict",

  "memory": {
    "pattern_confidence_threshold": 0.6,
    "semantic_search_enabled": true
  },

  "context_injection": {
    "max_patterns_per_query": 5,
    "min_pattern_relevance": 0.5
  },

  "performance": {
    "background_learning": true,
    "max_memory_mb": 512
  }
}
```

---

## Testing

### Test MCP Server

```bash
python sovr_mcp_server.py
# Should print: "SOVR MCP Server started"
# Press Ctrl+C to stop
```

### Test Observer

```bash
export PROJECT_ROOT=$(pwd)
export TOOL_NAME="Read"
export TOOL_PARAMS='{"file_path": "test.py"}'
export TOOL_RESULT='{"output": "content"}'

.claude/hooks/post-tool.sh
```

Check logs:

```bash
ls .devforge/claude_code_observations/
# Should see .jsonl file with today's date
```

### Test Skill

```bash
.claude/skills/sovr.sh summary
.claude/skills/sovr.sh patterns
```

---

## Troubleshooting

### MCP Server Not Connecting

1. Check `.claude/settings.local.json` has correct paths
2. Test server manually: `python sovr_mcp_server.py`
3. Restart Claude Code

### No Patterns Being Learned

1. Check settings: `cat .claude/sovr-settings.json | grep learning_enabled`
2. Verify hooks: `ls .claude/hooks/post-tool.sh`
3. Check observations: `ls .devforge/claude_code_observations/`

### Performance Issues

Reduce memory in settings:

```json
{
  "performance": {
    "max_memory_mb": 256,
    "lazy_load_components": true
  }
}
```

---

## Privacy & Safety

### Constitutional Firewall

All learning goes through PII/safety checks:

| Data Type | Action |
|-----------|--------|
| API keys, passwords | **BLOCKED** |
| Email, IP addresses | **SCRUBBED** |
| Unsafe code patterns | **BLOCKED** |
| Code patterns | **LEARNED** |

### Local-First

- All learning happens on your machine
- No data sent to cloud
- Works in air-gapped environments

---

## Files Created

| File | Purpose |
|------|---------|
| `sovr_mcp_server.py` | MCP server exposing learned patterns |
| `app/claude_code_adapter.py` | Lightweight SOVR interface |
| `app/claude_code_observer.py` | Passive learning from Claude actions |
| `.claude/hooks/post-tool.{sh,bat}` | Hook to trigger learning |
| `.claude/skills/sovr.{sh,bat}` | `/sovr` skill for explicit queries |
| `.claude/sovr-settings.json` | Configuration |
| `.claude/CLAUDE_CODE_INTEGRATION.md` | Full documentation |
| `install_claude_code_extension.py` | Automated installer |

---

## Documentation

- **Full Guide**: [.claude/CLAUDE_CODE_INTEGRATION.md](../.claude/CLAUDE_CODE_INTEGRATION.md)
- **SOVR Core**: [.claude/CLAUDE.md](../.claude/CLAUDE.md)
- **Architecture**: [.claude/ARCHITECTURE.md](../.claude/ARCHITECTURE.md)
- **Constitution**: [CONSTITUTION.md](CONSTITUTION.md)

---

<div align="center">

**Built by Teamack** | SOVR v0.1.0 Learning Extension

![Teamack](Teamack.png)

</div>
