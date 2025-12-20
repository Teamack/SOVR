# SOVR Learning Extension for Claude Code

Transform SOVR from a standalone development agent into a **passive learning extension** that makes Claude Code smarter with every interaction.

## What This Does

SOVR learns from your development patterns and injects relevant context into Claude Code automatically:

- **Passive Learning**: Watches Claude Code work without interfering
- **Context Injection**: Provides learned patterns as MCP resources
- **Pattern Recognition**: Learns from your code style, conventions, and fixes
- **Institutional Memory**: Remembers architectural decisions and common pitfalls

## Quick Start

### 1. Install SOVR

```bash
cd C:\Users\teamc\Documents\GitHub\SOVR_v_0.1.0\SOVR
pip install -e .
```

### 2. Enable MCP Server

Add to your `.claude/settings.local.json`:

```json
{
  "mcpServers": {
    "sovr-learning": {
      "command": "python",
      "args": ["C:/Users/teamc/Documents/GitHub/SOVR_v_0.1.0/SOVR/sovr_mcp_server.py"],
      "env": {
        "PROJECT_ROOT": "C:/Users/teamc/Documents/GitHub/SOVR_v_0.1.0/SOVR"
      }
    }
  }
}
```

**Note**: Adjust paths to match your actual installation location.

### 3. Enable Hooks (Optional for Enhanced Learning)

Hooks allow SOVR to learn from every Claude Code action:

**On Unix/Linux/Mac**:
```bash
# Hooks are already in .claude/hooks/post-tool.sh
# Just ensure it's executable (already done)
chmod +x .claude/hooks/post-tool.sh
```

**On Windows**:
```bash
# Hooks are in .claude/hooks/post-tool.bat
# No additional setup needed
```

### 4. Verify Installation

Start Claude Code and check that the MCP server is connected:

```bash
claude-code
# In Claude Code, type: /mcp list
# You should see "sovr-learning" in the list
```

## What Gets Learned

SOVR observes and learns from:

### 1. Code Patterns
- Error handling approaches (`try/except` patterns)
- Type hint conventions
- Logging strategies
- Docstring styles
- Async/await usage
- Context manager patterns

### 2. File Access Patterns
- Which files Claude reads together (context clues)
- File creation patterns (boilerplate templates)
- Directory structure preferences

### 3. Edit Patterns
- Common refactoring patterns
- Error fix patterns
- Style preferences (naming, formatting)
- Import organization

### 4. Development Workflows
- Test → Fix → Test cycles
- Build procedures
- Git workflows
- Deployment patterns

### 5. Architectural Decisions
- Why certain approaches were chosen
- Trade-offs discussed
- Patterns that worked/didn't work

## What Gets Injected Back

SOVR provides context to Claude Code through:

### MCP Resources

Access learned patterns as resources:
- `sovr://patterns/{id}` - Individual learned patterns
- `sovr://decisions/{id}` - Architectural decisions
- `sovr://project/summary` - High-level project understanding

### MCP Tools

Call SOVR functions directly:
- `query_learned_patterns` - Find relevant patterns for current context
- `log_observation` - Manually log something for SOVR to learn
- `get_similar_past_fixes` - Find how similar issues were fixed before

### MCP Prompts

Inject learned context into prompts:
- `sovr_context` - Inject project-specific learned context
- `sovr_conventions` - Project conventions and patterns

## Usage Examples

### Example 1: Claude Gets Context Automatically

When you're working on a file:

```
You: "Add error handling to the authenticate() function"

Claude: [Queries sovr://patterns for "error_handling" patterns]
Claude: Based on this project's patterns, I'll use the standard try/except
        with specific error classes that you've used in similar functions...
```

### Example 2: Explicit Pattern Query

```
You: "What's the standard way we handle database errors in this project?"

Claude: [Uses query_learned_patterns tool]
Claude: Based on 12 similar instances, this project uses:
        - Retry logic with exponential backoff
        - Logging to structured logger
        - Specific exception types (DatabaseError, ConnectionError)
        - Context managers for connections
```

### Example 3: Learning from Past Fixes

```
You: "I'm getting a KeyError in the user lookup function"

Claude: [Uses get_similar_past_fixes tool]
Claude: This looks similar to an issue fixed in commit abc123 where
        we added a .get() with default value instead of direct indexing...
```

### Example 4: Using the /sovr Skill

```
You: "/sovr what have we learned about authentication?"

Claude: [Queries SOVR patterns filtered by "authentication"]
Claude: Here are the authentication patterns learned:
        1. JWT tokens with 24h expiration (used 8 times)
        2. Password hashing with bcrypt (standard)
        3. Session validation on every API call
        ...
```

## Configuration

Edit `.claude/sovr-settings.json` to customize behavior:

### Essential Settings

```json
{
  "learning_enabled": true,           // Master switch
  "inject_context_automatically": true, // Auto-inject patterns
  "constitutional_mode": "strict"     // PII/safety protection level
}
```

### Memory Settings

```json
{
  "memory": {
    "path": ".devforge",              // Where memories are stored
    "max_event_age_days": 365,        // How long to keep observations
    "pattern_confidence_threshold": 0.6, // Min confidence to suggest
    "semantic_search_enabled": true    // Use semantic search
  }
}
```

### Context Injection Settings

```json
{
  "context_injection": {
    "max_patterns_per_query": 5,      // Max patterns to inject
    "min_pattern_relevance": 0.5,     // Min relevance score
    "include_architectural_decisions": true,
    "include_corrections": true       // Include past error fixes
  }
}
```

### Performance Settings

```json
{
  "performance": {
    "background_learning": true,      // Learn in background
    "lazy_load_components": true,     // Only load what's needed
    "cache_embeddings": true,         // Cache for speed
    "max_memory_mb": 512              // Max memory footprint
  }
}
```

## Architecture

### Data Flow

```
┌─────────────────────────────────────────────────────────┐
│                    Claude Code Session                   │
│                                                           │
│  User Request → Claude → Tool Call                       │
│                            ↓                              │
│                    [post-tool hook]                       │
│                            ↓                              │
│                  ClaudeCodeObserver                       │
│                            ↓                              │
│                  LightweightSOVR                          │
│                            ↓                              │
│                    ProjectMemory                          │
│                            ↓                              │
│              [Background: Pattern Extraction]             │
│                            ↓                              │
│                      MemoryGrid                           │
│                            ↓                              │
│            [Available via MCP Resources]                  │
│                            ↓                              │
│              Claude queries patterns                      │
│                            ↓                              │
│         Context-aware code generation                     │
└─────────────────────────────────────────────────────────┘
```

### Components

1. **MCP Server** (`sovr_mcp_server.py`)
   - Exposes resources, tools, and prompts
   - Runs as separate process
   - Communicates via JSON-RPC

2. **Observer** (`app/claude_code_observer.py`)
   - Watches Claude's tool calls
   - Extracts patterns from actions
   - Logs observations for learning

3. **Lightweight Adapter** (`app/claude_code_adapter.py`)
   - Minimal interface to SOVR
   - Fast queries, lazy loading
   - No heavy components (ForgeAgent, Simulator, etc.)

4. **Post-Tool Hook** (`.claude/hooks/post-tool.sh`)
   - Called after every tool invocation
   - Triggers observer asynchronously
   - Doesn't block Claude's workflow

## Memory Structure

```
.devforge/
├── events/                              # Raw event logs
│   └── 2025-01.jsonl
├── claude_code_observations/            # Observations from hooks
│   └── 2025-01-15.jsonl
├── memory.json                          # Learned patterns
├── decisions.json                       # Architectural decisions
├── corrections.json                     # Error fixes
├── semantic_cache/                      # Fast pattern search
│   └── semantic_index.json
└── episodes/                            # Episode persistence
    └── episodes_index.json
```

## Privacy & Safety

### Constitutional Firewall

All learning passes through SOVR's constitutional firewall:
- **PII Scrubbing**: Email, IP, credentials removed automatically
- **Safety Checks**: No unsafe code patterns learned
- **Audit Trail**: All decisions logged
- **Local-First**: No data leaves your machine

### What's Safe to Learn

✅ Code patterns and conventions
✅ Architectural decisions and rationale
✅ Error fixes (with PII scrubbed)
✅ Development workflows
✅ Project structure preferences

### What's Never Learned

❌ API keys, passwords, credentials
❌ Personal identifiable information
❌ Private data from files
❌ Unsafe code patterns (eval, exec, etc.)

## Troubleshooting

### MCP Server Not Starting

```bash
# Test MCP server manually
cd C:\Users\teamc\Documents\GitHub\SOVR_v_0.1.0\SOVR
python sovr_mcp_server.py

# Should print: "SOVR MCP Server started"
# Then Ctrl+C to stop
```

### Hooks Not Firing

```bash
# Check if hooks are executable (Unix)
ls -la .claude/hooks/post-tool.sh

# Test hook manually
export TOOL_NAME="Read"
export TOOL_PARAMS='{"file_path": "test.py"}'
export TOOL_RESULT='{"output": "content"}'
export PROJECT_ROOT=$(pwd)
.claude/hooks/post-tool.sh
```

### No Patterns Being Learned

Check settings:
```bash
cat .claude/sovr-settings.json | grep learning_enabled
# Should show: "learning_enabled": true
```

Check observations are being logged:
```bash
ls .devforge/claude_code_observations/
# Should see .jsonl files with today's date
```

### Performance Issues

Reduce memory footprint in settings:
```json
{
  "performance": {
    "max_memory_mb": 256,
    "lazy_load_components": true,
    "background_learning": true
  }
}
```

## Advanced Usage

### Custom Pattern Logging

Manually log patterns for SOVR to learn:

```python
from app.claude_code_adapter import LightweightSOVR
from pathlib import Path

sovr = LightweightSOVR(project_root=Path.cwd())

sovr.log_observation(
    event_type="custom_pattern",
    description="We always validate user input in API endpoints",
    file_path="app/api/users.py",
    metadata={
        "pattern_type": "security",
        "confidence": 0.95
    }
)
```

### Querying Patterns Programmatically

```python
from app.claude_code_adapter import LightweightSOVR
from pathlib import Path

sovr = LightweightSOVR(project_root=Path.cwd())

# Get patterns for current file
patterns = sovr.query_patterns(
    file_path="app/api/auth.py",
    context="authentication",
    limit=5
)

for pattern in patterns:
    print(f"{pattern['context']}: {pattern['description']}")
```

### Exporting Learned Knowledge

```bash
# Export patterns to markdown
python -m app.memory_cli export-patterns --format markdown > patterns.md

# Export decisions
python -m app.memory_cli export-decisions --format json > decisions.json
```

## Skill Definition

Create `.claude/skills/sovr.sh` for explicit invocation:

```bash
#!/bin/bash
# /sovr skill - Query SOVR's learned patterns
python -m app.claude_code_adapter query "$@"
```

Then use in Claude Code:
```
You: /sovr error handling patterns
Claude: [Queries SOVR and shows learned error handling patterns]
```

## Comparison: Standalone vs Extension

| Feature | Standalone SOVR | SOVR Extension |
|---------|----------------|----------------|
| Code Generation | ✅ Via ForgeAgent | ❌ Claude handles |
| Code Execution | ✅ Via Simulator | ❌ Claude handles |
| Debate System | ✅ Multi-agent | ❌ Claude decides |
| Pattern Learning | ✅ From patches | ✅ From Claude |
| Context Injection | ❌ Self-contained | ✅ Via MCP |
| Memory Footprint | ~4GB peak | ~512MB |
| Startup Time | ~10s | <1s (lazy load) |

## Next Steps

1. **Try it out**: Start Claude Code and watch SOVR learn from your workflow
2. **Check the logs**: See what patterns are being extracted in `.devforge/`
3. **Query patterns**: Use MCP tools to see what's been learned
4. **Customize**: Adjust `.claude/sovr-settings.json` to your preferences
5. **Give feedback**: Report issues or suggestions

## Resources

- [SOVR Core Documentation](.claude/CLAUDE.md)
- [Architecture Overview](.claude/ARCHITECTURE.md)
- [Memory System Guide](../docs/README_NUCLEAR.md)
- [Project Memory CLI](../app/memory_cli.py)

---

**Built by Teamack** | SOVR v0.1.0 Learning Extension
