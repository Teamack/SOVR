# SOVR v3.0 ARCHITECTURE
## Context-Learning AI System - Complete Technical Specification

**Generated from multi-persona debate:** Dec 5-6, 2025
**Consensus achieved across:** Architect, SafetyOfficer, Innovator, Minimalist, PerformanceEngineer

---

## Enterprise Evolution (December 6, 2025)

### Category Definition: AI Development Department (ADD)

SOVR is evolving from a development tool into a new software category: **AI Development Department**.

An ADD is a persistent, AI-staffed organizational unit that:
- Performs software development under human direction
- Accumulates institutional knowledge across projects
- Operates continuously (24/7 without human presence)
- Maintains full accountability through audit trails
- Learns from every interaction

### Enterprise Architecture Layers

```
┌─────────────────────────────────────────────────────────────────────┐
│                    SOVR Enterprise Platform                         │
│                                                                      │
│  Layer 4: User Interface (GUI/CLI/API/SDK)                          │
│  Layer 3: AI Development Department (Chief AI + Specialist Agents)  │
│  Layer 2: SOVR Plugins (LLM, Oracle, Debate, etc.)                  │
│  Layer 1: SOVR Core - CERTIFIED (<5,000 lines)                      │
│  Layer 0: Operating System                                           │
└─────────────────────────────────────────────────────────────────────┘
```

### Defense-Grade Core (sovr-core/)

The certifiable core provides:
- **Crypto:** FIPS 140-3 validated primitives
- **Sandbox:** Process isolation with resource limits
- **Audit:** Hash-chained, cryptographically signed logs
- **Auth:** Token-based with RBAC
- **Storage:** Encrypted at rest

### Compliance Path

1. **SOC 2 Type I** (Month 3) - Controls exist
2. **SOC 2 Type II** (Month 9) - Controls work over time
3. **FedRAMP Moderate** (Month 18) - Federal authorization
4. **CMMC Level 2** (Month 24) - DoD supply chain

### Full Debate Documentation

See `.claude/debates/` for complete documentation:
- `ACTIVE_DEBATE_001.md` - Strategic debate summary
- `DEBATE_TRANSCRIPT_001.md` - Full 4-round debate transcript
- `SYSTEM_SECURITY_PLAN.md` - SSP for compliance
- `COMPLIANCE_ROADMAP.md` - Certification timeline
- `TECHNICAL_IMPLEMENTATION_GUIDE.md` - Implementation details

---

## Executive Summary

SOVR v3.0 is a **local-first, constitutional, log-centric learning engine** that learns continuously from every development interaction, builds progressively richer context, and outperforms cloud AI through superior learned knowledge rather than superior models.

### Core Principle
**Learning > Thinking.** Current AI systems "think" about each request in isolation. SOVR v3 **learns** - building context that compounds exponentially, making each interaction better than the last.

### Three Foundational Guarantees
1. **Constitutional Safety**: Hardcoded PII firewall and unsafe code prevention (provably enforced)
2. **Local-First**: Zero cloud dependencies for core functionality, works in air-gapped environments
3. **Exponential Learning**: Context quality grows exponentially with usage, not linearly

---

## System Architecture

### Layer 0: Single Canonical Log (ProjectMemory)

**Component**: `app/project_memory.py` (enhanced v4)

**Role**: The only mutable source of truth for all system state.

**Structure**:
```
.devforge/
├── events/
│   ├── 2025-01.jsonl      # Monthly event logs
│   ├── 2025-02.jsonl
│   └── ...
└── checkpoints/
    └── memory_grid_v1.ckpt
```

**Event Schema**:
```python
@dataclass
class Event:
    event_id: str           # UUID
    timestamp: float        # Unix timestamp
    event_type: str         # interaction | patch | test_run | oracle_issue | etc.
    actor_id: str          # user | agent | system
    payload: Dict[str, Any] # Event-specific data (sanitized by constitutional kernel)
    hash: str              # SHA256 of serialized event
    prev_hash: str         # Hash of previous event (blockchain-style chaining)
    constitutional_verdict: ConstitutionalVerdict  # PII/safety check results
```

**Properties**:
- Append-only: No event is ever modified or deleted
- Cryptographically chained: Each event includes hash of previous event
- Tamper-evident: Broken chain indicates corruption
- Replayable: Entire system state can be reconstructed from log
- Constitutional: Every event vetted before persistence

---

### Layer 1: Derived Context (MemoryGrid v2)

**Component**: `app/memory/memory_grid.py` (enhanced)

**Role**: Read-optimized, columnar, shard-aware index layer for ultra-fast retrieval.

**Structure**:
```
.devforge/
├── memory_grid/
│   ├── hot/              # Recent interactions (mmap'd)
│   │   ├── repo_main/
│   │   │   ├── file_index.parquet
│   │   │   ├── symbol_index.parquet
│   │   │   └── pattern_index.parquet
│   │   └── ...
│   └── cold/             # Compacted historical data
│       └── archive_2025_q1.parquet
└── embeddings_cache/
    └── chunks/
        ├── file_<hash>_<model>.emb
        └── ...
```

**Features**:
- Columnar layout for specific query patterns (by_repo, by_file, by_symbol, by_pattern)
- Hot/cold segmentation: Recent data mmap'd, old data compacted
- Shard-aware: Per-repo, per-module sharding for O(log N) retrieval
- Embedding cache: Keyed by (file_id, chunk_hash, model_id) to avoid re-embedding
- Checkpointed: Derived from ProjectMemory, can be rebuilt on corruption

**Query Performance**:
- Context retrieval: O(log N) over sharded indices
- Hot path (edit → suggestion): Sub-100ms on consumer hardware
- Cold-start rebuild: Minutes (not hours) via checkpoints

---

### Layer 2: Constitutional Kernel

**Component**: `app/security_constitution.py` (hardened)

**Role**: Single, small, formally-analyzable module enforcing PII and safety guarantees.

**Public API** (frozen):
```python
@dataclass(frozen=True)
class ConstitutionalVerdict:
    allowed: bool
    reasons: List[str]
    redacted_payload: Dict[str, Any]
    safety_level: SafetyLevel  # SAFE | WARN | BLOCK

class ConstitutionalFirewall:
    """
    Hard, non-bypassable firewall.
    All learning and generation must pass through this.
    Implementation is pure and amenable to formal verification.
    """

    def vet_event_for_learning(self, event: Event) -> ConstitutionalVerdict:
        """Check if event can be safely persisted for learning."""
        pass

    def vet_embedding_payload(self, payload: Dict[str, Any]) -> ConstitutionalVerdict:
        """Check if data can be safely embedded."""
        pass

    def vet_generation_request(self, req: GenerationRequest) -> ConstitutionalVerdict:
        """Check if generation request is safe to process."""
        pass

    def vet_generation_output(self, output: str) -> ConstitutionalVerdict:
        """Check if generated code/text is safe to present."""
        pass
```

**Implementation Details**:
- Precompiled regex patterns for PII detection (email, IP, phone, credentials)
- AST-based unsafe code detection (eval, exec, SQL injection patterns)
- Zero-allocation hot paths (precompiled rules, no dynamic imports)
- Hash-based content scrubbing for identifiers
- Formally verifiable: Small state machine, property-tested

**Guarantees** (provable via static analysis):
- No PII ever reaches embeddings or logs
- No unsafe code patterns ever presented to user
- All decisions logged for audit/replay
- Constitutional layer cannot be bypassed (enforced at module boundary)

---

### Layer 3: Learning Orchestrator

**Component**: `app/learning_orchestrator.py` (new)

**Role**: Thin coordinator between interaction layer and context fabric.

**Architecture**:
```python
class LearningOrchestrator:
    """
    Orchestrates learning flows without heavy compute on hot path.
    All writes go through constitutional guardrail.
    """

    def __init__(
        self,
        firewall: ConstitutionalFirewall,
        audit_log: ProjectMemory,  # Writes events here
        context_store: GuardrailedContextStore,  # Writes derived context here
        model: LocalModelAdapter,
        compiler_worker: ContextCompilerWorker,  # Background processing
    ):
        self._firewall = firewall
        self._audit = audit_log
        self._context = context_store
        self._model = model
        self._compiler = compiler_worker

    def handle_interaction(
        self,
        event: Event,
        outcome: Optional[InteractionOutcome] = None
    ) -> None:
        """
        Main entry point from rest of SOVR.
        Called for every dev interaction (prompt, patch, test run).
        """
        # 1. Constitutional vetting
        verdict = self._firewall.vet_event_for_learning(event)

        # 2. Log decision to audit trail
        self._audit.append_event({
            "kind": "event_vetting",
            "event_type": event.type,
            "verdict": verdict,
        })

        if not verdict.allowed:
            return

        # 3. Enqueue for background learning (no heavy compute here)
        self._compiler.enqueue(verdict.redacted_payload, outcome)

    def build_generation_context(
        self,
        request: GenerationRequest
    ) -> Tuple[ContextBundle, ConstitutionalVerdict]:
        """
        Construct high-value, low-token context for generation.
        This is where exponential context compounding happens.
        """
        # 1. Constitutional vetting of request
        verdict = self._firewall.vet_generation_request(request)

        if not verdict.allowed:
            return ContextBundle.empty(), verdict

        # 2. Query derived context (fast, pre-compiled)
        base_context = self._context.query({
            "kind": "local_relevance",
            **request.to_dict()
        })

        project_summary = self._context.project_level_summary()

        # 3. Optimize for token efficiency (use learned summaries)
        optimized = self._optimize_context_for_tokens(
            base_context,
            project_summary
        )

        return ContextBundle(optimized), verdict
```

**Key Properties**:
- Thin: No heavy compute or graph traversals
- Batched: Events processed in batches via background worker
- Guardrailed: All writes go through constitutional firewall
- Fast: Hot path stays under 100ms

---

### Layer 4: Context Compiler Worker

**Component**: `app/knowledge/context_compiler.py` (new)

**Role**: Background service that turns raw events into distilled context.

**Processing Pipeline**:
```
ProjectMemory Events (batched)
    ↓
[Constitutional Filter] → Only sanitized events
    ↓
[Pattern Extraction] → Coding idioms, architectural rules
    ↓
[Embedding Generation] → With caching, delta computation
    ↓
[Pattern Distillation] → Compress into reusable abstractions
    ↓
[GuardrailedContextStore Write] → Update MemoryGrid
```

**Batching Strategy**:
- Time-based: Process every 5 seconds
- Size-based: Process every 100 events
- Whichever comes first

**Caching Strategy**:
```python
embedding_cache_key = (file_id, chunk_hash, model_id)

if cache_hit:
    # Use cached embedding
    embedding = cache[embedding_cache_key]
else:
    # Compute and cache
    embedding = model.embed(sanitized_chunk)
    cache[embedding_cache_key] = embedding
```

**Pattern Distillation**:
```python
# Before/after pairs → Compact pattern representation
pattern = {
    "pattern_id": uuid(),
    "context": "error_handling",
    "embedding_delta": compute_delta(emb_before, emb_after),
    "change_kind": "add_try_except",
    "tests_validated": ["test_network_timeout"],
    "frequency": 5,  # Seen 5 times
    "confidence": 0.92,  # 92% success rate
}
```

---

### Layer 5: Guardrailed Context Store

**Component**: `app/memory/guardrailed_context_store.py` (new)

**Role**: Only legal way to write derived context. Enforces constitutional compliance.

**Interface**:
```python
class GuardrailedContextStore:
    """
    Single write API for MemoryGrid.
    Enforces constitutional checks on all writes.
    """

    def __init__(
        self,
        memory_grid: MemoryGrid,
        firewall: ConstitutionalFirewall,
        audit_log: ProjectMemory,
    ):
        self._grid = memory_grid
        self._firewall = firewall
        self._audit = audit_log

    def record_pattern(
        self,
        pattern: Pattern
    ) -> Result[PatternId, ConstraintViolation]:
        """
        Record a learned pattern.
        Constitutional check ensures no PII/unsafe code in pattern.
        """
        # 1. Vet pattern data
        verdict = self._firewall.vet_pattern_data(pattern.to_dict())

        # 2. Log decision
        self._audit.append_event({
            "kind": "pattern_write_attempt",
            "pattern_id": pattern.pattern_id,
            "verdict": verdict,
        })

        if not verdict.allowed:
            return Err(ConstraintViolation(verdict.reasons))

        # 3. Write to MemoryGrid
        pattern_id = self._grid.write_pattern(verdict.redacted_payload)

        return Ok(pattern_id)

    def query(self, query: ContextQuery) -> ContextBundle:
        """
        Query context (read-only, no constitutional check needed).
        """
        return self._grid.query(query)
```

**Enforcement**:
- Ban all direct MemoryGrid writes (enforced via linting rule)
- All writers must use GuardrailedContextStore
- Constitutional decisions logged to audit trail

---

### Layer 6: Local Model Adapter

**Component**: `app/LLM_caller.py` (enhanced)

**Role**: Abstraction over local LLMs/embedders with constitutional guardrails.

**Interface**:
```python
class LocalModelAdapter:
    """
    Standardized interface for local models.
    All operations guarded by constitutional firewall.
    """

    def __init__(
        self,
        provider: str,  # 'ollama' | 'llamacpp' | 'local'
        firewall: ConstitutionalFirewall,
        audit_log: ProjectMemory,
    ):
        self._provider = provider
        self._firewall = firewall
        self._audit = audit_log

    def embed(self, text: str) -> List[float]:
        """
        Generate embedding for text.
        Constitutional check ensures no PII in input.
        """
        verdict = self._firewall.vet_embedding_payload({"text": text})

        self._audit.append_event({
            "kind": "embedding_request",
            "verdict": verdict,
        })

        if not verdict.allowed:
            return [0.0] * 384  # Zero embedding if blocked

        return self._call_embedding_model(verdict.redacted_payload["text"])

    def generate(
        self,
        prompt: str,
        constraints: Dict[str, Any]
    ) -> GenerationResult:
        """
        Generate code/text from prompt.
        Constitutional checks on both input and output.
        """
        # 1. Vet request
        request_verdict = self._firewall.vet_generation_request({
            "prompt": prompt,
            "constraints": constraints,
        })

        if not request_verdict.allowed:
            return GenerationResult.blocked(request_verdict.reasons)

        # 2. Call model
        output = self._call_generation_model(
            request_verdict.redacted_payload["prompt"],
            constraints,
        )

        # 3. Vet output
        output_verdict = self._firewall.vet_generation_output(output)

        # 4. Log both decisions
        self._audit.append_event({
            "kind": "generation_attempt",
            "request_verdict": request_verdict,
            "output_verdict": output_verdict,
        })

        if not output_verdict.allowed:
            return GenerationResult.blocked(output_verdict.reasons)

        return GenerationResult.success(output_verdict.redacted_payload)
```

**Local-First Implementation**:
- Default: Ollama for LLMs, sentence-transformers for embeddings
- Fallback: llama.cpp, GGUF models
- No network calls in core paths
- Optional cloud sync is separate module

---

## Data Flow

### Learning Flow (Interaction → Context)

```
User Interaction
    ↓
[Normalized Event] → {"type": "patch_applied", "files": [...], ...}
    ↓
[LearningOrchestrator.handle_interaction]
    ↓
[ConstitutionalFirewall.vet_event_for_learning] → PII scrubbed, safety checked
    ↓
[ProjectMemory.append_event] → Cryptographically chained log
    ↓
[ContextCompilerWorker.enqueue] → Background processing (batched)
    ↓
[Pattern Extraction + Embedding] → With caching
    ↓
[GuardrailedContextStore.record_pattern] → Constitutional check + MemoryGrid write
    ↓
✓ Pattern Available for Future Context
```

### Generation Flow (Request → Response)

```
Generation Request
    ↓
[LearningOrchestrator.build_generation_context]
    ↓
[ConstitutionalFirewall.vet_generation_request] → Request sanitized
    ↓
[GuardrailedContextStore.query] → Fast, pre-compiled context retrieval
    ↓
[Context Optimization] → Use learned summaries to reduce tokens
    ↓
[LocalModelAdapter.generate] → Constitutional check on input
    ↓
[Model Inference] → Local-only, no network
    ↓
[ConstitutionalFirewall.vet_generation_output] → Output safety check
    ↓
✓ Safe, Contextually-Informed Response
```

---

## Exponential Context Compounding

### How Context Grows Over Time

**Interaction 1**:
- Raw event logged
- Basic file/symbol indexing
- Context quality: **10/100**

**Interaction 10**:
- 10 events analyzed
- 3 patterns identified (error handling, naming conventions)
- Context quality: **25/100**

**Interaction 100**:
- 100 events, 25 patterns
- Project-level summaries ("uses hexagonal architecture")
- Decision records ("chose optimistic locking for orders")
- Hotspot detection (files with high change frequency)
- Context quality: **60/100**

**Interaction 1000**:
- 1000 events, 150 patterns
- Rich architectural understanding
- Common pitfalls database
- Style guide auto-derived
- Cross-file relationship graph
- Context quality: **90/100**

**Interaction 10000**:
- 10000 events, 500 patterns
- Deep domain knowledge
- Predictive bug detection
- Optimal refactoring suggestions
- Context quality: **95/100**

### Token Efficiency Over Time

```
Interaction 1:   LLM receives 5000 tokens context → 80% generic, 20% specific
Interaction 100: LLM receives 3000 tokens context → 30% generic, 70% specific
Interaction 1000: LLM receives 1500 tokens context → 10% generic, 90% specific
```

**Result**: Same or better suggestions with 70% fewer tokens required.

---

## Performance Characteristics

### Latency Targets (Consumer Hardware)

| Operation | Target | Measurement |
|-----------|--------|-------------|
| Event ingestion | < 10ms | Log append + hash |
| Constitutional check | < 5ms | Precompiled rules |
| Context retrieval | < 100ms | Sharded index lookup |
| Embedding (cached) | < 1ms | Hash table lookup |
| Embedding (uncached) | < 500ms | Local model call |
| Full generation | < 2s | Context + model + safety |

### Memory Footprint

| Component | Baseline | Peak |
|-----------|----------|------|
| ProjectMemory (mmap) | 10MB | 50MB |
| MemoryGrid hot segment | 50MB | 150MB |
| Embedding cache | 100MB | 500MB |
| Constitutional kernel | 5MB | 5MB |
| Model (in-process) | 2GB | 4GB |
| **Total** | **~2.2GB** | **~4.7GB** |

### Scalability

| Repo Size | Index Time | Query Time | Storage |
|-----------|------------|------------|---------|
| 1K files | 30s | 50ms | 100MB |
| 10K files | 5min | 100ms | 1GB |
| 100K files | 30min | 200ms | 10GB |

---

## Implementation Modules

### New Modules (v3.0)

1. `app/learning_orchestrator.py` - Learning coordinator
2. `app/knowledge/context_compiler.py` - Background pattern extraction
3. `app/memory/guardrailed_context_store.py` - Constitutional write enforcement
4. `app/security_constitution.py` - Enhanced with formal kernel

### Enhanced Modules

5. `app/project_memory.py` - Add cryptographic chaining
6. `app/memory/memory_grid.py` - Add columnar layout, sharding, hot/cold segments
7. `app/LLM_caller.py` - Add constitutional guardrails, local-only enforcement

### Integration Points

8. `app/forge_agent.py` - Use LearningOrchestrator for context
9. `dev_agent_coordinator.py` - Hook interaction events to orchestrator
10. `app/execution_simulator.py` - Emit test outcomes as events

---

## Migration Path

### Phase 0: Foundation (Week 1-2)
- Harden `security_constitution.py` with frozen API
- Add cryptographic chaining to `ProjectMemory`
- Implement `GuardrailedContextStore` wrapper

### Phase 1: Learning Engine (Week 3-4)
- Implement `LearningOrchestrator`
- Implement `ContextCompilerWorker`
- Hook to existing ForgeAgent flows

### Phase 2: Optimization (Week 5-6)
- Add columnar layout to MemoryGrid
- Implement hot/cold segmentation
- Add embedding cache

### Phase 3: Validation (Week 7-8)
- Property testing of constitutional kernel
- End-to-end learning validation
- Performance benchmarking

---

## Testing Strategy

### Unit Tests
- Constitutional firewall: 100% coverage, property-based tests
- Event log: Hash chain integrity, replay consistency
- Context store: Write guardrails, query correctness

### Integration Tests
- Full learning flow: Event → Pattern → Context → Generation
- Performance: Latency targets on reference hardware
- Security: PII/safety violation detection

### Formal Verification
- Constitutional kernel: Model-check state machine
- Hash chain: Prove tamper-evidence property
- Guardrails: Prove no-bypass property

---

## Deployment

### Local Development
```bash
# Install dependencies
pip install -e ".[v3]"

# Initialize v3 learning engine
sovr init --v3

# Run with learning enabled
sovr dev --learning
```

### Air-Gapped Production
```bash
# Package with local models
sovr package --include-models --target=airgapped.tar.gz

# Deploy to secure environment
tar xzf airgapped.tar.gz
./sovr-airgapped/bin/sovr dev
```

### Optional Cloud Sync
```bash
# Enable encrypted sync (sanitized data only)
sovr config set cloud_sync.enabled=true
sovr config set cloud_sync.endpoint=https://sync.example.com
sovr sync
```

---

## Success Metrics

### Learning Metrics
- Pattern extraction rate: > 10 patterns per 100 interactions
- Context reuse rate: > 80% of generations use learned patterns
- Token efficiency: 50% reduction after 1000 interactions

### Quality Metrics
- Patch success rate: > 95% after 100 interactions
- Safety violation rate: < 0.1% (aspirational: 0%)
- PII leakage rate: 0% (enforced by constitution)

### Performance Metrics
- Context retrieval: < 100ms p99
- End-to-end generation: < 2s p50
- Memory footprint: < 5GB peak on consumer hardware

---

## Conclusion

SOVR v3.0 achieves the **industry-defining shift from thinking to learning** through:

1. **Constitutional Guarantees**: Provably enforced PII firewall and safety constraints
2. **Exponential Context**: Knowledge compounds over time, not just stored
3. **Local-First**: Works in air-gapped environments without compromising capabilities
4. **Performance**: Sub-second context retrieval on consumer hardware
5. **Auditability**: Cryptographically chained, replayable event log

This architecture positions SOVR as the first AI system that truly **learns from experience** while maintaining **provable safety** in **secure environments** - a combination no cloud AI can match.

---

*Built by Teamack - SOVR v0.1.0 - The AI Development Department*
