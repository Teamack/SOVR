# Migration Guide: SOVR v1 → v2 (Nuclear Arsenal)

## Overview

SOVR v2.0 maintains **100% backward compatibility** with v1.0 while adding nuclear features.

You can:
- ✅ Use v2 exactly like v1 (no changes needed)
- ✅ Enable nuclear features incrementally
- ✅ Run both versions side-by-side

---

## Quick Migration (3 steps)

### 1. Install Nuclear Arsenal
```bash
python setup_nuclear.py
```

### 2. Test Existing Workflow
```bash
# Your v1 commands still work:
python dev_agent_coordinator.py

# Or use the new nuclear version:
python dev_agent_coordinator_nuclear.py
```

### 3. Enable Nuclear Features
```bash
# Start using nuclear commands:
dev-nuclear> oracle          # Health analysis
dev-nuclear> predict         # Bug predictions
dev-nuclear> onboard <task>  # Onboarding guides
```

**That's it!** You're now running the nuclear arsenal.

---

## What's Different?

### File Structure (Before)
```
your-project/
├── dev_agent_coordinator.py
├── codebase_indexer.py
├── context_builder.py
├── LLM_caller.py
├── patch_parser.py
├── project_memory.py
├── patcher.py
└── .devforge/
    ├── memory.json
    ├── decisions.json
    └── corrections.json
```

### File Structure (After)
```
your-project/
├── dev_agent_coordinator.py           # v1 (unchanged)
├── dev_agent_coordinator_nuclear.py   # v2 (new!)
├── codebase_indexer.py
├── context_builder.py
├── LLM_caller.py
├── patch_parser.py
├── project_memory.py
├── patcher.py
│
├── temporal_intelligence.py            # NEW
├── oracle_analyzer.py                  # NEW
├── expert_assistant.py                 # NEW
├── impact_analyzer.py                  # NEW
├── execution_simulator.py              # NEW
│
└── .devforge/
    ├── memory.json
    ├── decisions.json
    ├── corrections.json
    └── temporal_cache/                 # NEW
    └── oracle_cache/                   # NEW
    └── impact_cache/                   # NEW
```

---

## Command Comparison

### v1.0 Commands
```bash
dev> request add authentication
dev> reindex
dev> status
dev> memory
dev> decision
dev> prefer max_line_length 88
dev> quit
```

### v2.0 Commands (All v1 commands still work, plus:)
```bash
dev-nuclear> request add authentication    # Enhanced with impact analysis + simulation
dev-nuclear> oracle                         # NEW: Health analysis
dev-nuclear> predict                        # NEW: Bug predictions
dev-nuclear> onboard add authentication     # NEW: Onboarding guide
dev-nuclear> impact auth/login.py          # NEW: Impact analysis
dev-nuclear> simulate                       # NEW: Test in sandbox
dev-nuclear> reindex                        # Same as v1
dev-nuclear> status                         # Same as v1
dev-nuclear> memory                         # Same as v1
dev-nuclear> quit                           # Same as v1
```

---

## New Workflow Options

### Conservative Migration (Keep using v1, add features gradually)
```bash
# Week 1: Keep using v1
python dev_agent_coordinator.py

# Week 2: Try oracle health checks
python dev_agent_coordinator_nuclear.py --oracle

# Week 3: Add onboarding guides
dev-nuclear> onboard <task>

# Week 4: Enable full nuclear mode
python dev_agent_coordinator_nuclear.py
```

### Aggressive Migration (All features immediately)
```bash
# Switch to nuclear version immediately
python dev_agent_coordinator_nuclear.py

# Enable all features
dev-nuclear> request add feature    # Auto-runs impact + simulation
```

---

## Feature-by-Feature Migration

### Temporal Intelligence

**What it does**: Git history analysis, bug predictions

**Migration steps**:
1. Ensure you're in a git repo (required)
2. Run: `dev-nuclear> predict`
3. Review bug predictions
4. No configuration needed - works automatically

**Example**:
```bash
dev-nuclear> predict

🕰️  Temporal Intelligence Stats:
  Total commits: 1,247
  Contributors: 8
  Bug predictions: 5
  High-risk files: 2

🔮 Bug Predictions:

1. app/core/payment.py
   Confidence: 80%
   Reason: Bug cascade pattern: 3 bug fixes in recent history
```

---

### Oracle Analyzer

**What it does**: Proactive code analysis, health monitoring

**Migration steps**:
1. Run first analysis: `dev-nuclear> oracle`
2. Review health score
3. Address critical issues
4. Run weekly for ongoing monitoring

**Example**:
```bash
dev-nuclear> oracle

🔮 Running Oracle analysis...
📊 Health Score: 87/100
⚠️  Issues Found: 23

🚨 CRITICAL (2):
  - Fix these immediately

⚠️  WARNINGS (12):
  - Address when convenient

💡 Recommendations:
  🚨 Address 2 critical security/safety issues immediately
```

---

### Expert Assistant

**What it does**: Generates onboarding guides for tasks

**Migration steps**:
1. Try it on your next task: `dev-nuclear> onboard <task>`
2. Review generated guide
3. Use scaffolding code as starting point

**Example**:
```bash
dev-nuclear> onboard add payment processing

🎓 Generating onboarding guide...

======================================================================
ONBOARDING GUIDE: add payment processing
======================================================================

⏱️  ESTIMATED TIME: 3-6 hours

🏗️  ARCHITECTURAL CONTEXT:
[Shows relevant files, patterns, examples]

⚠️  COMMON PITFALLS:
[Shows mistakes to avoid]

🏗️  SCAFFOLDING CODE:
[Auto-generated boilerplate]
======================================================================
```

---

### Impact Analyzer

**What it does**: Business risk assessment for changes

**Migration steps**:
1. Analyze before major changes: `dev-nuclear> impact <file>`
2. Review risk level and deployment strategy
3. Follow recommended deployment plan

**Example**:
```bash
dev-nuclear> impact auth/login.py

📊 Analyzing business impact...

🚨 RISK LEVEL: CRITICAL

👥 ESTIMATED USERS AFFECTED: ALL USERS (100%)
💰 REVENUE RISK: MEDIUM - User access affected

📋 DEPLOYMENT STRATEGY:
  1. Deploy to staging
  2. Extensive testing (24-48 hours)
  3. Canary release to 1% of traffic
  ...
```

---

### Execution Simulator

**What it does**: Tests changes before applying

**Migration steps**:
1. Enabled automatically when using `request` command in nuclear mode
2. Or disable with: `process_request(task, simulate=False)`
3. Review simulation results before applying

**Example**:
```bash
dev-nuclear> request add feature

[... generates patches ...]

🧪 Simulating changes...

======================================================================
SIMULATION RESULTS
======================================================================

✅ SIMULATION PASSED

✅ Compilation: PASSED
✅ Tests: PASSED

📋 RECOMMENDATION:
  ✅ Safe to apply - all checks passed

Simulation passed. Apply patches? [Y/n]:
```

---

## Configuration Changes

### Environment Variables (No changes needed)

v1 and v2 use the same environment variables:
```bash
# .env file (unchanged)
ANTHROPIC_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
MISTRAL_API_KEY=your_key_here
```

### Project Memory (Backward compatible)

Your existing `.devforge/` directory works with v2:
- ✅ Existing patterns preserved
- ✅ Existing decisions preserved
- ✅ Existing corrections preserved
- ✅ New caches added automatically

---

## Performance Comparison

### v1.0 Typical Operation
```
Request → Index → Context → LLM → Patch → Apply
Time: 10-15 seconds
Memory: 50MB
```

### v2.0 Full Nuclear Mode
```
Request → Onboard → Index → Temporal → Context → 
  Oracle → LLM → Impact → Simulate → Patch → Apply
Time: 30-60 seconds (with simulation)
Memory: 150MB (peak: 300MB during simulation)
```

### v2.0 Optimized Mode (Skip optional features)
```bash
# Disable simulation and impact analysis for speed
agent.process_request(task, simulate=False, analyze_impact=False)

Time: 12-18 seconds
Memory: 80MB
```

---

## Troubleshooting

### Issue: "Temporal Intelligence not available"
**Cause**: Not in a git repository
**Fix**: `git init` or disable temporal features

### Issue: "Oracle analysis taking too long"
**Cause**: Large codebase
**Fix**: Run oracle less frequently, or exclude certain directories

### Issue: "Simulation sandbox creation failed"
**Cause**: Insufficient disk space or permissions
**Fix**: Check disk space, run with sudo if needed

### Issue: "Out of memory during simulation"
**Cause**: Large project + limited RAM
**Fix**: Disable simulation: `--no-simulate` flag

---

## Rollback Plan

If you need to roll back to v1:

```bash
# 1. Just use the v1 coordinator
python dev_agent_coordinator.py

# 2. Or remove nuclear files
rm temporal_intelligence.py
rm oracle_analyzer.py
rm expert_assistant.py
rm impact_analyzer.py
rm execution_simulator.py
rm dev_agent_coordinator_nuclear.py

# 3. Your .devforge/ data is preserved
# You can upgrade again anytime
```

---

## Best Practices

### When to Use v1 (Original)
- Quick, simple changes
- Low-risk files
- Performance-critical situations
- You know exactly what to do

### When to Use v2 (Nuclear)
- Complex changes
- High-risk files (authentication, payment, core logic)
- Onboarding new team members
- Learning unfamiliar codebases
- Before major refactors

### Hybrid Approach (Recommended)
```bash
# Daily work: Use v2
python dev_agent_coordinator_nuclear.py

# Quick fixes: Use v1
python dev_agent_coordinator.py --request "fix typo"

# Weekly health check: Use v2 oracle
python dev_agent_coordinator_nuclear.py --oracle
```

---

## Next Steps

1. ✅ Run `python setup_nuclear.py`
2. ✅ Try `dev-nuclear> oracle` for first health check
3. ✅ Try `dev-nuclear> onboard <task>` for your next task
4. ✅ Read `README_NUCLEAR.md` for full documentation
5. ✅ Join our community for updates and support

---

## Support

- **Documentation**: README_NUCLEAR.md
- **Issues**: GitHub Issues
- **Questions**: GitHub Discussions

---

**Migration complete! Welcome to the nuclear arsenal. 🚀**
