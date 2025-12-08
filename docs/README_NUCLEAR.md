# SOVR v2.0 - Nuclear Arsenal Edition

## 🚀 The AI Dev Tool That Obliterates Competition

SOVR (Self-Optimizing Versioning Repository) is now armed with **nuclear features** that make every other dev tool obsolete.

---

## 🔥 What's New: The Nuclear Arsenal

### 1. **Temporal Intelligence** 🕰️
- Understands your codebase as a **living timeline**
- Knows *why* every line exists, *when* it changed, *who* changed it
- Predicts future bugs based on historical patterns
- Answers: "When was this bug introduced?" in seconds

### 2. **Oracle Analyzer** 🔮
- **Proactive intelligence** - finds problems before you do
- Continuous background analysis
- Health scoring (0-100)
- Auto-detects security issues, performance bottlenecks, code smells
- Daily reports: "Here's what's about to break"

### 3. **Expert Assistant** 🎓
- **Zero-context onboarding** for new developers
- Generates complete onboarding guides for any task
- Instant architectural context
- Common pitfalls database
- Auto-generates scaffolding code

### 4. **Impact Analyzer** 📊
- Maps code changes to **business outcomes**
- Calculates revenue risk
- Estimates users affected
- Generates deployment strategies
- Speaks boardroom language

### 5. **Execution Simulator** 🧪
- **Test changes before applying them**
- Creates isolated sandbox
- Runs full test suite
- Catches breaking changes at proposal time
- Zero-risk deployments

### 6. **Memory System v3** 🧠
- **Semantic search** - TF-IDF based similarity across past events
- **Episode persistence** - Fast startup with indexed episode loading
- **Adaptive decay** - Per-file temporal decay tuning
- **Indexed queries** - O(1) lookup by file path or error class
- CLI commands: `semantic-stats`, `decay --learn`

---

## 📦 Installation

### Basic Installation
```bash
pip install -e .
```

### Nuclear Arsenal (Recommended)
```bash
pip install -e ".[nuclear]"
```

---

## 🎮 Quick Start

### Basic Mode (Original Features)
```bash
python dev_agent_coordinator.py
```

### Nuclear Mode (All Features Enabled)
```bash
python dev_agent_coordinator_nuclear.py
```

Or use the command:
```bash
sovr-nuclear
```

---

## 💻 Usage Examples

### Interactive Mode
```bash
$ python dev_agent_coordinator_nuclear.py

DEV AGENT v2.0 – NUCLEAR ARSENAL EDITION
========================================

Core Commands:
  request <task>         - Process development request
  reindex                - Rebuild code index
  status                 - Show project status

Nuclear Arsenal Commands:
  oracle                 - Run Oracle health analysis
  predict                - Show bug predictions
  onboard <task>         - Generate onboarding guide
  impact <file>          - Analyze change impact
  simulate               - Test next changes in sandbox

dev-nuclear> oracle

🔮 Running Oracle analysis...
📊 Health Score: 87/100
⚠️  Issues Found: 23

🚨 CRITICAL (2):
  - auth/login.py:45
    Security risk: Hardcoded API key
  - database/models.py:128
    SQL injection risk with string formatting

💡 Recommendations:
  🚨 Address 2 critical security/safety issues immediately
  ⚡ Optimize performance bottlenecks (5 detected)
```

### CLI Mode
```bash
# Run Oracle analysis
python dev_agent_coordinator_nuclear.py --oracle

# Show bug predictions
python dev_agent_coordinator_nuclear.py --predict

# Process single request
python dev_agent_coordinator_nuclear.py --request "add authentication"
```

### Generate Onboarding Guide
```bash
dev-nuclear> onboard add payment processing

🎓 Generating onboarding guide for: add payment processing

======================================================================
ONBOARDING GUIDE: add payment processing
======================================================================

⏱️  ESTIMATED TIME: 3-6 hours

🏗️  ARCHITECTURAL CONTEXT:

PaymentController:
  Location: app/core/payment_controller.py
  Purpose: Handles all payment processing logic
  Key methods: process_payment, refund, validate_card
  Usage:
  from app.core.payment_controller import PaymentController
  instance = PaymentController()

📐 PATTERNS WE USE:

DECISION: Always use Stripe for payments
  We chose Stripe for PCI compliance and ease of use
  Reason: Reduces security liability

PATTERN: Error handling in payment flows
  Context: payment processing
  Use: Always wrap payment calls in try/except...

⚠️  COMMON PITFALLS:
  - Don't store credit card data (PCI violation)
  - Always log payment attempts for audit
  - Test with Stripe test keys first

🧪 TESTS TO WRITE:
  - Unit tests for PaymentController methods
  - Integration test for full payment flow
  - Test error conditions (declined cards, etc.)

🏗️  SCAFFOLDING CODE:
[Auto-generated boilerplate code here]

Ready to start? I'll help you every step of the way!
======================================================================
```

### Analyze Impact
```bash
dev-nuclear> impact auth/login.py

📊 Analyzing business impact of changes to: auth/login.py

======================================================================
IMPACT ANALYSIS: auth/login.py
======================================================================

🚨 RISK LEVEL: CRITICAL

🎯 BUSINESS FEATURES AFFECTED:
  - Authentication (CRITICAL)
  - User Sessions (HIGH)

👥 ESTIMATED USERS AFFECTED: ALL USERS (100%)
💰 REVENUE RISK: MEDIUM - User access affected

⚙️  AFFECTED FUNCTIONS (8):
  - login
  - logout
  - validate_session
  - refresh_token
  - check_permissions

🔗 DEPENDENT FILES (12):
  - app/core/api.py
  - app/ui/dashboard.py
  - app/core/permissions.py
  ... and 9 more

📋 DEPLOYMENT STRATEGY:
  1. Deploy to staging
  2. Extensive testing (24-48 hours)
  3. Canary release to 1% of traffic
  4. Monitor for 2 hours
  5. Gradually increase to 5%, 25%, 50%, 100%

💡 RECOMMENDATIONS:
  🚨 Schedule change during low-traffic window
  🚨 Have rollback personnel on standby
  🔐 Verify user sessions aren't invalidated

======================================================================
```

---

## 🏗️ Architecture

```
SOVR v2.0 Architecture
======================

User Request
     ↓
┌────────────────────────────────────┐
│   Expert Assistant                 │  ← Generates onboarding
│   (Zero-context collaboration)     │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Codebase Indexer                 │  ← Finds relevant files
│   (AST-based analysis)             │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Temporal Intelligence            │  ← Adds git history context
│   (Time machine)                   │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Context Builder                  │  ← Assembles prompt
│   + Project Memory (v3)            │
│   + Oracle Insights                │
│   + Semantic Search                │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   LLM Caller                       │  ← Generates patches
│   (Claude/GPT/Mistral/Local)       │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Patch Parser                     │  ← Extracts patches
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Impact Analyzer                  │  ← Assesses risk
│   (Business intelligence)          │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Execution Simulator              │  ← Tests in sandbox
│   (The test chamber)               │
└────────────────────────────────────┘
     ↓
┌────────────────────────────────────┐
│   Patcher                          │  ← Applies changes
│   (Fuzzy semantic patching)        │
└────────────────────────────────────┘
     ↓
✅ Changes Applied
```

---

## 🎯 Use Cases

### 1. Solo Developers
- Maintain consistency across growing projects
- Learn from your own corrections
- Never forget architectural decisions

### 2. Small Teams
- Onboard new devs in 1 day instead of 3 weeks
- Catch bugs before they reach production
- Enforce coding standards automatically

### 3. Legacy Codebases
- Understand why code exists (temporal intelligence)
- Predict where bugs will appear
- Safe refactoring with impact analysis

---

## 🔒 Safety Features

### Multi-Layer Validation
1. **Syntax Check** - AST parsing before apply
2. **Test Suite** - Full test run in sandbox
3. **Impact Analysis** - Business risk assessment
4. **Simulation** - Dry run in isolated environment
5. **Rollback Plan** - Automatic rollback strategy

### You're Protected From:
- ❌ Breaking production
- ❌ Introducing security holes
- ❌ Regression bugs
- ❌ Performance degradation
- ❌ Deployment disasters

---

## 📊 Performance

Typical operation times:
- **Index codebase**: 2-5 seconds (10,000 lines)
- **Oracle analysis**: 5-10 seconds
- **Impact analysis**: 1-2 seconds
- **Simulation**: 10-30 seconds (includes test suite)
- **Patch application**: <1 second

Memory usage:
- **Baseline**: ~50MB
- **With nuclear features**: ~150MB
- **Peak (simulation)**: ~300MB

---

## 🤝 Contributing

We welcome contributions! Priority areas:
1. Additional analyzers (complexity, coupling, etc.)
2. More LLM providers
3. IDE integrations (VS Code, JetBrains)
4. Enhanced pattern learning algorithms

---

## 📜 License

MIT License - See LICENSE file

---

## 🆘 Support

- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
- **Email**: support@sovr.dev

---

## 🎯 Roadmap

### Q1 2025
- [x] Temporal intelligence
- [x] Oracle analyzer
- [x] Expert assistant
- [x] Impact analyzer
- [x] Execution simulator
- [x] Memory System v3 (semantic search, episode persistence, adaptive decay)

### Q2 2025
- [ ] VS Code extension
- [ ] Conversational architect
- [ ] Economic modeler
- [ ] Self-healing production monitor

### Q3 2025
- [ ] Hive mind network
- [ ] Cross-project intelligence
- [ ] Plugin ecosystem

### Q4 2025
- [ ] Enterprise features
- [ ] Cloud sync
- [ ] Team collaboration

---

## ⭐ Star History

If this tool saves you time, please star the repo!

---

**Built with controlled fury by T. M. McTigue**
*For developers who refuse to tolerate mediocrity*
