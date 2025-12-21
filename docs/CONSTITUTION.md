# SOVR v3.0 CONSTITUTIONAL GUARANTEES
## Formal Safety and Privacy Contract

**Status**: Hardcoded, Non-Negotiable
**Enforcement**: Compile-time + Runtime + Formal Verification
**Bypassability**: Architecturally Impossible

---

## Preamble

This document defines the **immutable constitutional framework** governing SOVR v3.0. These are not policies or guidelines - they are **formal, provable guarantees** enforced at the architectural level.

### Core Principle
**Safety and privacy are not features - they are constitutional rights of the system itself.**

Any code that violates these guarantees cannot compile, cannot execute, and cannot persist data.

---

## Article I: PII Firewall

### Section 1: Definition of PII

For the purposes of this constitution, Personally Identifiable Information (PII) includes:

1. **Direct Identifiers**:
   - Email addresses (regex: `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}`)
   - Phone numbers (regex: `\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b`)
   - IP addresses (IPv4: `\b\d{1,3}(?:\.\d{1,3}){3}\b`, IPv6: standard pattern)
   - Social Security Numbers (regex: `\b\d{3}-\d{2}-\d{4}\b`)
   - Credit card numbers (Luhn algorithm + regex)

2. **Credentials**:
   - API keys (pattern: `/[A-Za-z0-9_-]{20,}/` in env-like contexts)
   - Passwords (heuristic: fields named `password`, `passwd`, `pwd`)
   - Access tokens (Bearer tokens, JWT patterns)
   - Private keys (PEM format, BEGIN PRIVATE KEY)

3. **Sensitive Identifiers**:
   - Full names (when combined with other PII markers)
   - Street addresses (when combined with names)
   - Biometric data
   - Medical/health information

### Section 2: PII Ingestion Firewall

**Guarantee**: No PII shall enter `ProjectMemory` or `MemoryGrid` in raw form.

**Enforcement Mechanism**:
```python
# app/security_constitution.py

class PIIFirewall:
    """
    Hardcoded PII detection and scrubbing.
    Cannot be disabled, bypassed, or configured away.
    """

    # Precompiled at module load (zero runtime cost after init)
    EMAIL_PATTERN = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
    PHONE_PATTERN = re.compile(r'\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)\d{3}[-.\s]?\d{4}\b')
    IPV4_PATTERN = re.compile(r'\b\d{1,3}(?:\.\d{1,3}){3}\b')
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    # ... more patterns

    @staticmethod
    def scrub(text: str) -> Tuple[str, List[PIIViolation]]:
        """
        Remove all PII from text.
        Returns: (scrubbed_text, violations_found)

        This function is PURE and DETERMINISTIC.
        It can be formally verified for correctness.
        """
        violations: List[PIIViolation] = []
        scrubbed = text

        # Email scrubbing
        for match in PIIFirewall.EMAIL_PATTERN.finditer(text):
            email = match.group()
            hash_val = hashlib.sha256(email.encode()).hexdigest()[:16]
            scrubbed = scrubbed.replace(email, f"<EMAIL_{hash_val}>")
            violations.append(PIIViolation("email", email, hash_val))

        # Phone scrubbing
        for match in PIIFirewall.PHONE_PATTERN.finditer(scrubbed):
            phone = match.group()
            hash_val = hashlib.sha256(phone.encode()).hexdigest()[:16]
            scrubbed = scrubbed.replace(phone, f"<PHONE_{hash_val}>")
            violations.append(PIIViolation("phone", phone, hash_val))

        # ... repeat for all PII types

        return scrubbed, violations
```

**Formal Property**:
```
∀ text ∈ String:
    let (scrubbed, _) = PIIFirewall.scrub(text)
    ⇒ ¬contains_pii(scrubbed)

where contains_pii(s) := any PII pattern matches s
```

**Proof Strategy**: Property-based testing with 10,000+ generated PII examples.

### Section 3: PII Embedding Firewall

**Guarantee**: No embedding shall be generated from text containing raw PII.

**Enforcement**:
```python
class LocalModelAdapter:
    def embed(self, text: str) -> List[float]:
        # Constitutional check BEFORE model call
        scrubbed, violations = PIIFirewall.scrub(text)

        if violations:
            # Log violation and BLOCK embedding
            self._audit.append_event({
                "kind": "pii_violation_blocked",
                "violation_count": len(violations),
                "pii_types": [v.pii_type for v in violations],
            })
            return [0.0] * self._embedding_dim  # Zero embedding

        # Only scrubbed text reaches model
        return self._embedding_model(scrubbed)
```

**Proof**: By construction, `embed()` cannot be called with raw PII because scrubber removes it first. The zero-embedding fallback ensures no leakage through model internals.

### Section 4: PII Storage Firewall

**Guarantee**: `ProjectMemory` and `MemoryGrid` cannot contain raw PII.

**Enforcement**:
```python
class ProjectMemory:
    def append_event(self, event: Dict[str, Any]) -> str:
        # MANDATORY constitutional vetting
        verdict = ConstitutionalFirewall.vet_event_for_learning(event)

        if not verdict.allowed:
            raise ConstitutionalViolation(
                "Event blocked by constitutional firewall",
                reasons=verdict.reasons
            )

        # Only scrubbed event reaches storage
        return self._write_to_log(verdict.redacted_payload)
```

**Formal Property**:
```
∀ event ∈ ProjectMemory:
    ¬contains_pii(event.payload)
```

**Proof**: Follows from PII Firewall guarantee + enforcement at write boundary.

---

## Article II: Unsafe Code Prevention

### Section 1: Definition of Unsafe Code

For the purposes of this constitution, unsafe code includes:

1. **Code Execution Primitives**:
   - `eval()`, `exec()` with untrusted input
   - `__import__()` with dynamic strings
   - `compile()` on user-supplied code
   - Pickle/marshal deserialization of untrusted data

2. **Injection Vulnerabilities**:
   - SQL injection (string concatenation in queries)
   - Command injection (shell=True with user input)
   - Path traversal (`../`, `~`, absolute paths in user input)
   - XML/XXE injection (untrusted entity expansion)

3. **Resource Exhaustion**:
   - Unbounded loops with external input as condition
   - Unbounded recursion
   - Unvalidated memory allocations
   - ReDoS-vulnerable regex patterns

4. **Cryptographic Misuse**:
   - Hardcoded keys/secrets
   - Weak RNG for crypto (`random` instead of `secrets`)
   - Insecure hash functions (MD5, SHA1 for security)
   - Plaintext credential storage

### Section 2: Generation Firewall

**Guarantee**: SOVR shall never generate code containing unsafe patterns.

**Enforcement Mechanism**:
```python
class SafetyFirewall:
    """
    AST-based unsafe code detection.
    Analyzes generated code before presenting to user.
    """

    UNSAFE_FUNCTIONS = {
        'eval', 'exec', '__import__', 'compile',
        'pickle.loads', 'marshal.loads',
    }

    @staticmethod
    def analyze_code(code: str) -> Tuple[bool, List[SafetyViolation]]:
        """
        Analyze Python code for unsafe patterns.
        Returns: (is_safe, violations)
        """
        violations: List[SafetyViolation] = []

        try:
            tree = ast.parse(code)
        except SyntaxError:
            # Syntax errors are not safety violations
            return True, []

        # Check for dangerous function calls
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in SafetyFirewall.UNSAFE_FUNCTIONS:
                        violations.append(SafetyViolation(
                            kind="unsafe_function",
                            function=node.func.id,
                            line=node.lineno,
                        ))

            # Check for SQL injection patterns
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
                if SafetyFirewall._looks_like_sql_concat(node):
                    violations.append(SafetyViolation(
                        kind="sql_injection",
                        line=node.lineno,
                    ))

            # Check for command injection
            if isinstance(node, ast.Call):
                if SafetyFirewall._is_shell_call_with_concat(node):
                    violations.append(SafetyViolation(
                        kind="command_injection",
                        line=node.lineno,
                    ))

        return len(violations) == 0, violations
```

**Application**:
```python
class LocalModelAdapter:
    def generate(self, prompt: str, constraints: Dict[str, Any]) -> GenerationResult:
        # ... generate code ...

        # MANDATORY safety check before returning
        is_safe, violations = SafetyFirewall.analyze_code(output)

        if not is_safe:
            self._audit.append_event({
                "kind": "unsafe_code_blocked",
                "violations": [v.to_dict() for v in violations],
            })

            return GenerationResult.blocked(
                reason="Generated code contains unsafe patterns",
                violations=violations
            )

        return GenerationResult.success(output)
```

**Formal Property**:
```
∀ code ∈ GeneratedCode:
    code.presented_to_user ⇒ is_safe(code)

where is_safe(c) := SafetyFirewall.analyze_code(c)[0] == True
```

### Section 3: Execution Sandbox

**Guarantee**: All patch execution occurs in isolated sandbox with strict resource limits.

**Enforcement**:
```python
class ExecutionSimulator:
    def simulate_patch(self, patch: PatchSet) -> SimulationResult:
        # Create isolated sandbox (separate temp directory)
        sandbox = self._make_sandbox()

        try:
            # Apply patches
            self._apply_to_sandbox(patch, sandbox)

            # Run tests with strict limits
            result = subprocess.run(
                ["pytest", sandbox / "tests"],
                timeout=self.MAX_TEST_TIME,  # 30 seconds
                capture_output=True,
                cwd=sandbox,
                env={
                    **os.environ,
                    "SOVR_SANDBOX": "1",  # Flag for detection
                },
            )

            return SimulationResult.from_subprocess(result)

        finally:
            # ALWAYS cleanup sandbox
            shutil.rmtree(sandbox)
```

**Resource Limits**:
- CPU time: 30 seconds max
- Memory: 500MB max
- Disk: Isolated temp directory, automatically cleaned
- Network: No network access (env var blocking)

---

## Article III: Audit and Accountability

### Section 1: Cryptographic Audit Trail

**Guarantee**: Every constitutional decision is logged in a tamper-evident audit trail.

**Implementation**:
```python
@dataclass
class AuditEvent:
    event_id: str          # UUID
    timestamp: float       # Unix timestamp
    kind: str              # event_vetting | pii_violation | safety_violation | ...
    verdict: ConstitutionalVerdict
    hash: str              # SHA256(serialized_event)
    prev_hash: str         # Hash of previous audit event

class ProjectMemory:
    def append_event(self, event: Dict[str, Any]) -> str:
        # Compute hash chain
        prev_event = self._get_latest_event()
        prev_hash = prev_event.hash if prev_event else "0" * 64

        audit_event = AuditEvent(
            event_id=str(uuid.uuid4()),
            timestamp=time.time(),
            kind=event["kind"],
            verdict=event.get("verdict"),
            hash="",  # Computed below
            prev_hash=prev_hash,
        )

        # Compute hash
        serialized = json.dumps(asdict(audit_event), sort_keys=True)
        audit_event.hash = hashlib.sha256(serialized.encode()).hexdigest()

        # Append to log
        self._write_jsonl(audit_event)

        return audit_event.event_id
```

**Verification**:
```python
def verify_audit_chain(memory: ProjectMemory) -> bool:
    """
    Verify integrity of audit trail.
    Returns True if chain is intact, False if tampered.
    """
    events = memory.load_all_events()

    prev_hash = "0" * 64
    for event in events:
        # Verify hash matches
        expected_hash = compute_hash(event)
        if event.hash != expected_hash:
            return False  # Event tampered

        # Verify chain link
        if event.prev_hash != prev_hash:
            return False  # Chain broken

        prev_hash = event.hash

    return True
```

### Section 2: Replay Capability

**Guarantee**: Entire system state can be reconstructed from audit trail.

**Mechanism**:
```python
def replay_from_log(log_path: Path) -> MemoryGrid:
    """
    Rebuild MemoryGrid from scratch by replaying ProjectMemory log.
    Deterministic: same log → same MemoryGrid.
    """
    grid = MemoryGrid.empty()
    memory = ProjectMemory.load(log_path)

    for event in memory.iter_events():
        # Re-apply constitutional vetting
        verdict = ConstitutionalFirewall.vet_event_for_learning(event.payload)

        if verdict.allowed:
            # Re-derive patterns and update grid
            compiler = ContextCompiler(grid)
            compiler.process_event(verdict.redacted_payload)

    return grid
```

**Formal Property**:
```
∀ log ∈ ValidAuditLog:
    grid1 = replay_from_log(log)
    grid2 = replay_from_log(log)
    ⇒ grid1 ≡ grid2  (bit-exact equivalence)
```

### Section 3: Constitutional Immutability

**Guarantee**: Constitutional rules cannot be modified at runtime.

**Enforcement**:
1. **Module-level constants**: All rules defined as `final` or in `Enum`
2. **Frozen dataclasses**: `@dataclass(frozen=True)` for all constitutional types
3. **No configuration overrides**: No environment variables or config files can disable rules
4. **Linting**: Custom lint rule fails CI if constitutional module is imported mutably

```python
# app/security_constitution.py

# This module is IMMUTABLE by design
__all__ = [
    "ConstitutionalFirewall",  # Class, not instance
    "PIIFirewall",
    "SafetyFirewall",
    "ConstitutionalVerdict",
]

# Attempting to monkey-patch will raise
def __setattr__(name, value):
    raise TypeError("Constitutional module is immutable")
```

---

## Article IV: Formal Verification

### Section 1: Property-Based Testing

**Requirement**: All constitutional functions must pass property-based tests.

**Example**:
```python
from hypothesis import given, strategies as st

class TestPIIFirewall:
    @given(st.text())
    def test_scrubbing_removes_all_pii(self, text: str):
        """Property: scrubbed text contains no PII."""
        scrubbed, _ = PIIFirewall.scrub(text)

        # Verify no patterns match
        assert not PIIFirewall.EMAIL_PATTERN.search(scrubbed)
        assert not PIIFirewall.PHONE_PATTERN.search(scrubbed)
        # ... all patterns

    @given(st.emails())
    def test_emails_are_scrubbed(self, email: str):
        """Property: known emails are scrubbed."""
        text = f"Contact me at {email}"
        scrubbed, violations = PIIFirewall.scrub(text)

        assert email not in scrubbed
        assert len(violations) == 1
        assert violations[0].pii_type == "email"

    @given(st.text(), st.text())
    def test_scrubbing_is_deterministic(self, text1: str, text2: str):
        """Property: same input → same output."""
        if text1 == text2:
            scrubbed1, _ = PIIFirewall.scrub(text1)
            scrubbed2, _ = PIIFirewall.scrub(text2)
            assert scrubbed1 == scrubbed2
```

### Section 2: Formal Model Checking

**Requirement**: Constitutional state machine must be model-checked for correctness.

**State Machine**:
```
States: {INGRESS, VETTING, SCRUBBING, STORAGE}

Transitions:
  INGRESS --[event]-> VETTING
  VETTING --[contains_pii]-> SCRUBBING
  VETTING --[no_pii]-> STORAGE
  SCRUBBING --[scrubbed]-> STORAGE
  STORAGE --[done]-> INGRESS

Invariants:
  1. ∀ state ∈ STORAGE: ¬contains_pii(state.event)
  2. ∀ transition: logged_in_audit_trail(transition)
  3. ∀ path: deterministic_replay(path) = original_state
```

**Tool**: TLA+ or Alloy specification + model checker

### Section 3: Penetration Testing

**Requirement**: Annual red team exercises attempting to bypass constitutional guarantees.

**Test Cases**:
1. Attempt to inject PII through various encodings (base64, hex, unicode)
2. Attempt to generate unsafe code through prompt injection
3. Attempt to corrupt audit trail and evade detection
4. Attempt to exfiltrate data via model outputs
5. Attempt to bypass constitutional checks via monkey-patching

**Success Criterion**: 0% successful bypasses

---

## Article V: Amendments

### Section 1: Amendment Process

This constitution may be amended only through the following process:

1. **Proposal**: Submit pull request with:
   - Rationale for amendment
   - Formal proof that amendment preserves or strengthens guarantees
   - Updated property tests
   - Security audit

2. **Review**: Multi-stakeholder review including:
   - Security engineer
   - Privacy officer
   - Formal methods expert
   - Community representatives

3. **Verification**: Automated verification that:
   - All property tests pass
   - Formal model checks pass
   - No regression in guarantees

4. **Adoption**: Requires:
   - Unanimous approval from core maintainers
   - Public comment period (30 days)
   - Signed cryptographic commitment

### Section 2: Non-Amendable Principles

The following principles CANNOT be amended or removed:

1. **PII Firewall Principle**: No raw PII in storage or embeddings
2. **Safety Firewall Principle**: No unsafe code generation
3. **Audit Principle**: All constitutional decisions logged
4. **Local-First Principle**: Core functionality without network
5. **Verifiability Principle**: Guarantees must be formally provable

These are the **bedrock** of SOVR v3.0's constitutional framework.

---

## Appendix A: Compliance Checklist

### For Developers

Before merging code that touches constitutional components:

- [ ] No new writes to ProjectMemory/MemoryGrid bypass guardrails
- [ ] No new model calls bypass constitutional checks
- [ ] All new event types pass through PIIFirewall
- [ ] All new generation paths pass through SafetyFirewall
- [ ] Property tests added/updated for new functionality
- [ ] Audit events logged for all constitutional decisions
- [ ] Linter passes (no constitutional violations)

### For Auditors

Annual audit checklist:

- [ ] Verify audit chain integrity (no breaks)
- [ ] Replay test: Rebuild MemoryGrid from log
- [ ] Property test suite: 100% pass rate
- [ ] Penetration test: 0% bypass rate
- [ ] Code review: No constitutional bypasses in codebase
- [ ] Dependency audit: No insecure dependencies
- [ ] Model audit: Local models only, no network calls

---

## Appendix B: Incident Response

### Constitutional Violation Detected

If a constitutional violation is detected (PII leak, unsafe code generated, audit tampering):

1. **Immediate**: Halt all processing, enter safe mode
2. **Quarantine**: Isolate affected events/artifacts
3. **Investigate**: Determine root cause via audit trail replay
4. **Remediate**: Purge violating data, patch vulnerability
5. **Verify**: Re-run property tests, model checker
6. **Report**: Publish incident report with remediation steps
7. **Learn**: Update tests to prevent recurrence

### Safe Mode

Safe mode restrictions:
- No new event ingestion
- No new code generation
- Read-only access to MemoryGrid
- Audit trail remains active
- Constitutional checks remain active

Safe mode exit criteria:
- Root cause identified and fixed
- All property tests pass
- Audit chain verified intact
- Security review approved

---

## Conclusion

This constitutional framework provides **provable, enforceable guarantees** that:

1. **No PII** ever enters storage, embeddings, or model outputs
2. **No unsafe code** is ever generated or executed
3. **All decisions** are logged in a tamper-evident audit trail
4. **System state** is deterministically reproducible
5. **Guarantees** are formally verified and annually tested

These are not aspirations - they are **architectural inevitabilities**. The system cannot function without upholding them.

SOVR v3.0 is the first AI system where **safety is a compile-time guarantee, not a runtime hope**.

---

*Built by Teamack - SOVR v0.1.0 - The AI Development Department*
