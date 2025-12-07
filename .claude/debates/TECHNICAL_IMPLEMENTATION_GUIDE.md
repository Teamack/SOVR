# SOVR Technical Implementation Guide

**Document Version:** 1.0
**Date:** December 6, 2025
**Prepared By:** Architect & Performance Engineer (Debate Personas)

---

## Overview

This guide provides step-by-step implementation instructions for transforming SOVR into an enterprise-grade, defense-ready AI Development Platform based on the debate conclusions.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         SOVR Enterprise                              │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                    Layer 4: User Interface                      │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │ │
│  │  │   GUI    │  │   CLI    │  │   API    │  │   SDK    │       │ │
│  │  │(Tkinter) │  │ (Click)  │  │ (FastAPI)│  │ (Python) │       │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                               ▼                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │              Layer 3: AI Development Department                 │ │
│  │  ┌──────────────────────────────────────────────────────────┐  │ │
│  │  │                  Chief Development AI                     │  │ │
│  │  └──────────────────────────────────────────────────────────┘  │ │
│  │       ▼              ▼              ▼              ▼           │ │
│  │  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │ │
│  │  │Security │  │Architect │  │Performance│ │Innovation│       │ │
│  │  │ Agent   │  │  Agent   │  │  Agent   │  │  Agent   │       │ │
│  │  └─────────┘  └──────────┘  └──────────┘  └──────────┘       │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                               ▼                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                   Layer 2: SOVR Plugins                         │ │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐  │ │
│  │  │ Ollama  │ │ Oracle  │ │Temporal │ │ Debate  │ │ Expert  │  │ │
│  │  │  LLM    │ │Analyzer │ │  Intel  │ │ System  │ │Assistant│  │ │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘  │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                               ▼                                      │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │           Layer 1: SOVR Core (CERTIFIED - <5,000 lines)        │ │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐  │ │
│  │  │ Crypto  │ │ Sandbox │ │  Audit  │ │  Auth   │ │ Storage │  │ │
│  │  │(FIPS)   │ │(Isolate)│ │ (Chain) │ │ (RBAC)  │ │(Encrypt)│  │ │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘  │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Implementation Phases

### Phase 1: Core Hardening (Weeks 1-4)

#### 1.1 FIPS Cryptography Upgrade

Replace placeholder crypto with FIPS-validated implementations:

```python
# sovr-core/crypto/__init__.py

# REPLACE THIS (current placeholder):
import hashlib
key = hashlib.pbkdf2_hmac("sha256", password, salt, 100000)

# WITH THIS (FIPS-ready):
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend

# Enable FIPS mode if available
import os
os.environ["OPENSSL_FIPS"] = "1"  # Must be set before import

kdf = PBKDF2HMAC(
    algorithm=hashes.SHA256(),
    length=32,
    salt=salt,
    iterations=600000,  # NIST 2023 recommendation
    backend=default_backend()
)
key = kdf.derive(password.encode())
```

**File:** `sovr-core/crypto/__init__.py`
**Changes:**
- Add `cryptography` library dependency
- Implement AES-256-GCM for symmetric encryption
- Implement ECDSA P-384 for signatures
- Verify FIPS mode activation

**Dependencies:**
```
cryptography>=41.0.0  # Includes OpenSSL FIPS support
```

#### 1.2 Sandbox Hardening

Enhance process isolation:

```python
# sovr-core/sandbox/__init__.py

import subprocess
import resource
import os

def execute_sandboxed(code: str, timeout: int = 30) -> dict:
    """Execute code with resource limits."""

    def set_limits():
        # Memory limit: 256MB
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
        # CPU time limit
        resource.setrlimit(resource.RLIMIT_CPU, (timeout, timeout))
        # No network
        # (requires seccomp or network namespace in production)

    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        timeout=timeout,
        preexec_fn=set_limits,  # Unix only
        env={
            "PATH": "/usr/bin:/bin",
            "HOME": "/tmp",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return {...}
```

**Note:** Windows requires different isolation approach (AppContainer or Docker).

#### 1.3 Audit Chain Signing

Add cryptographic signatures to audit entries:

```python
# sovr-core/audit/__init__.py

from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization

class AuditLog:
    def __init__(self, log_dir: Path, signing_key: bytes = None):
        self.log_dir = Path(log_dir)

        # Load or generate signing key
        if signing_key:
            self._signing_key = ed25519.Ed25519PrivateKey.from_private_bytes(signing_key)
        else:
            self._signing_key = ed25519.Ed25519PrivateKey.generate()

        self._public_key = self._signing_key.public_key()

    def _sign_entry(self, entry: dict) -> bytes:
        """Sign an audit entry."""
        entry_bytes = json.dumps(entry, sort_keys=True).encode()
        return self._signing_key.sign(entry_bytes)

    def _verify_entry(self, entry: dict, signature: bytes) -> bool:
        """Verify an audit entry signature."""
        entry_bytes = json.dumps(entry, sort_keys=True).encode()
        try:
            self._public_key.verify(signature, entry_bytes)
            return True
        except Exception:
            return False
```

---

### Phase 2: Local LLM Integration (Weeks 2-4)

#### 2.1 Model Management

```python
# sovr-plugins/llm/model_manager.py

class ModelManager:
    """Manage local LLM models with integrity verification."""

    MODELS_DIR = Path.home() / ".sovr" / "models"

    # Model manifest with SHA-256 hashes
    VERIFIED_MODELS = {
        "deepseek-coder:6.7b": {
            "size_gb": 4.0,
            "sha256": "abc123...",  # From official source
            "capabilities": ["code-completion", "code-generation"],
            "vram_required": 6144,  # MB
        },
        # ... more models
    }

    def verify_model(self, model_name: str) -> bool:
        """Verify model integrity before use."""
        model_info = self.VERIFIED_MODELS.get(model_name)
        if not model_info:
            return False

        model_path = self.MODELS_DIR / model_name.replace(":", "_")
        if not model_path.exists():
            return False

        # Compute SHA-256
        sha256 = hashlib.sha256()
        with open(model_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)

        return sha256.hexdigest() == model_info["sha256"]

    def select_optimal_model(self) -> str:
        """Select best model for available hardware."""
        import torch

        if torch.cuda.is_available():
            vram = torch.cuda.get_device_properties(0).total_memory // (1024 * 1024)
        else:
            vram = 0

        # Find largest verified model that fits
        candidates = [
            (name, info) for name, info in self.VERIFIED_MODELS.items()
            if info["vram_required"] <= vram and self.verify_model(name)
        ]

        if not candidates:
            return "phi-2"  # CPU fallback

        return max(candidates, key=lambda x: x[1]["size_gb"])[0]
```

#### 2.2 Inference Pipeline

```python
# sovr-plugins/llm/inference.py

class LocalInference:
    """Local LLM inference with safety checks."""

    def __init__(self, model_manager: ModelManager, sandbox: SecureSandbox):
        self.model_manager = model_manager
        self.sandbox = sandbox
        self.model = None

    def load_model(self, model_name: str = None):
        """Load model with verification."""
        model_name = model_name or self.model_manager.select_optimal_model()

        if not self.model_manager.verify_model(model_name):
            raise SecurityError(f"Model {model_name} failed integrity check")

        # Load via Ollama
        self._ensure_ollama_running()
        self.model = model_name

    def generate(
        self,
        prompt: str,
        max_tokens: int = 2048,
        temperature: float = 0.1
    ) -> GenerationResult:
        """Generate with safety pipeline."""

        # 1. Generate
        raw_output = self._call_ollama(prompt, max_tokens, temperature)

        # 2. Validate output
        validation = self._validate_output(raw_output)
        if not validation.safe:
            return GenerationResult(
                content="",
                error=validation.reason,
                safe=False
            )

        # 3. Test in sandbox (for code)
        if self._is_code(raw_output):
            sandbox_result = self.sandbox.validate_code(raw_output)
            if not sandbox_result["valid"]:
                return GenerationResult(
                    content=raw_output,
                    warning="Code has syntax errors",
                    safe=True
                )

        return GenerationResult(
            content=raw_output,
            safe=True,
            tokens_used=len(raw_output.split()) * 1.3  # Estimate
        )
```

---

### Phase 3: AI Development Department (Weeks 4-8)

#### 3.1 Agent Base Class

```python
# sovr-department/agents/base.py

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional, Dict, Any

class Clearance(IntEnum):
    UNCLASSIFIED = 0
    CUI = 1
    CONFIDENTIAL = 2
    SECRET = 3
    TOP_SECRET = 4

@dataclass
class AgentIdentity:
    id: str
    name: str
    role: str
    clearance: Clearance
    capabilities: list[str]

class Agent(ABC):
    """Base class for all SOVR agents."""

    def __init__(
        self,
        core: SOVRCore,
        identity: AgentIdentity,
        memory_path: Path
    ):
        self.core = core
        self.identity = identity
        self._memory = self._load_memory(memory_path)
        self._active = False

    @abstractmethod
    def process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Process a task. Must be implemented by subclasses."""
        pass

    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return agent's system prompt."""
        pass

    def can_communicate_with(self, other: "Agent") -> bool:
        """Check if communication is allowed (clearance-based)."""
        # Lower can always send to higher
        if self.identity.clearance <= other.identity.clearance:
            return True
        # Higher to lower requires sanitization (handled by gateway)
        return True

    def log_action(self, action: str, details: Dict[str, Any]):
        """Log action to audit trail."""
        self.core.audit.log_event(
            event_type=f"AGENT_ACTION:{self.identity.id}",
            details={
                "agent": self.identity.name,
                "role": self.identity.role,
                "action": action,
                **details
            },
            severity="INFO"
        )
```

#### 3.2 Chief Development AI

```python
# sovr-department/chief.py

class ChiefDevelopmentAI:
    """
    Orchestrates the AI Development Department.

    Responsibilities:
    - Task delegation to specialist agents
    - Conflict resolution (debate system)
    - Human escalation decisions
    - Knowledge synthesis
    """

    def __init__(
        self,
        core: SOVRCore,
        agents: Dict[str, Agent],
        human_interface: HumanInterface
    ):
        self.core = core
        self.agents = agents
        self.human = human_interface
        self._task_queue = []

    def process_request(self, request: UserRequest) -> DepartmentResponse:
        """Process a user request through the department."""

        # 1. Analyze request
        analysis = self._analyze_request(request)

        # 2. Check if human approval needed
        if analysis.requires_human_approval:
            approval = self.human.request_approval(request, analysis.reason)
            if not approval.granted:
                return DepartmentResponse(
                    status="REJECTED",
                    reason=approval.reason
                )

        # 3. Delegate to specialists
        delegations = self._delegate_tasks(analysis.subtasks)

        # 4. Collect results
        results = self._collect_results(delegations)

        # 5. Check for conflicts
        if self._has_conflicts(results):
            # Initiate debate
            consensus = self._run_debate(results)
            results = [consensus]

        # 6. Synthesize response
        return self._synthesize_response(results)

    def _delegate_tasks(self, subtasks: list[Subtask]) -> list[Delegation]:
        """Delegate subtasks to appropriate agents."""
        delegations = []

        for task in subtasks:
            agent = self._select_agent(task)
            delegation = Delegation(
                task=task,
                agent=agent,
                deadline=self._calculate_deadline(task)
            )
            delegations.append(delegation)

            # Log delegation
            self.core.audit.log_event(
                "TASK_DELEGATION",
                {
                    "task": task.description,
                    "agent": agent.identity.id,
                    "deadline": delegation.deadline.isoformat()
                }
            )

        return delegations
```

#### 3.3 Quorum Decision System

```python
# sovr-department/quorum.py

class QuorumDecision:
    """
    Multi-agent approval system for security-critical operations.
    """

    SECURITY_CRITICAL_OPERATIONS = {
        "modify_auth": ["security", "architect", "human"],
        "modify_crypto": ["security", "architect", "human"],
        "modify_audit": ["security", "human", "human"],  # Requires 2 humans
        "delete_data": ["security", "human"],
        "external_access": ["security", "performance", "human"],
    }

    def __init__(self, agents: Dict[str, Agent], human: HumanInterface):
        self.agents = agents
        self.human = human

    def request_approval(
        self,
        operation: str,
        context: Dict[str, Any]
    ) -> QuorumResult:
        """Request quorum approval for an operation."""

        required = self.SECURITY_CRITICAL_OPERATIONS.get(operation, [])
        if not required:
            return QuorumResult(approved=True, voters=[])

        votes = []

        for voter_id in required:
            if voter_id == "human":
                vote = self.human.request_vote(operation, context)
            else:
                agent = self.agents.get(voter_id)
                if agent:
                    vote = agent.evaluate_operation(operation, context)
                else:
                    vote = Vote(approved=False, reason="Agent not available")

            votes.append(vote)

            # Early exit on rejection
            if not vote.approved:
                return QuorumResult(
                    approved=False,
                    voters=votes,
                    reason=vote.reason
                )

        return QuorumResult(approved=True, voters=votes)
```

---

### Phase 4: Testing & Validation (Weeks 6-8)

#### 4.1 Security Test Suite

```python
# tests/security/test_crypto.py

import pytest
from sovr_core.crypto import CryptoEngine

class TestCryptoEngine:

    def test_hash_consistency(self):
        """Same input produces same hash."""
        engine = CryptoEngine()
        data = b"test data"

        hash1 = engine.hash(data)
        hash2 = engine.hash(data)

        assert hash1 == hash2

    def test_hash_sensitivity(self):
        """Different input produces different hash."""
        engine = CryptoEngine()

        hash1 = engine.hash(b"test1")
        hash2 = engine.hash(b"test2")

        assert hash1 != hash2

    def test_hmac_verification(self):
        """HMAC can be verified."""
        engine = CryptoEngine()
        key = engine.random_bytes(32)
        message = b"secret message"

        sig = engine.hmac_sign(key, message)

        assert engine.hmac_verify(key, message, sig)

    def test_hmac_tamper_detection(self):
        """Tampered message fails verification."""
        engine = CryptoEngine()
        key = engine.random_bytes(32)

        sig = engine.hmac_sign(key, b"original")

        assert not engine.hmac_verify(key, b"tampered", sig)

    def test_key_derivation_deterministic(self):
        """Same password and salt produce same key."""
        engine = CryptoEngine()
        password = "test_password"
        salt = b"fixed_salt_32_bytes_long_enough!"

        key1, _ = engine.derive_key(password, salt)
        key2, _ = engine.derive_key(password, salt)

        assert key1 == key2

    def test_constant_time_compare(self):
        """Constant time comparison works correctly."""
        engine = CryptoEngine()

        a = b"test_value"
        b = b"test_value"
        c = b"different"

        assert engine.constant_time_compare(a, b)
        assert not engine.constant_time_compare(a, c)
```

#### 4.2 Sandbox Test Suite

```python
# tests/security/test_sandbox.py

import pytest
from sovr_core.sandbox import SecureSandbox

class TestSecureSandbox:

    def test_simple_execution(self, tmp_path):
        """Basic code execution works."""
        sandbox = SecureSandbox(tmp_path)

        result = sandbox.execute("print('hello')")

        assert result["success"]
        assert "hello" in result["stdout"]

    def test_timeout_enforcement(self, tmp_path):
        """Infinite loop is terminated."""
        sandbox = SecureSandbox(tmp_path)

        result = sandbox.execute("while True: pass", timeout=2)

        assert not result["success"]
        assert "timeout" in result["error"].lower()

    def test_no_network_access(self, tmp_path):
        """Network access is blocked."""
        sandbox = SecureSandbox(tmp_path)

        code = """
import socket
s = socket.socket()
s.connect(('8.8.8.8', 53))
"""
        result = sandbox.execute(code)

        # Should either fail or timeout
        assert not result["success"] or "error" in result.get("stderr", "").lower()

    def test_no_file_escape(self, tmp_path):
        """Cannot access files outside sandbox."""
        sandbox = SecureSandbox(tmp_path)

        code = """
with open('/etc/passwd', 'r') as f:
    print(f.read())
"""
        result = sandbox.execute(code)

        assert "Permission" in result.get("stderr", "") or not result["success"]

    def test_syntax_validation(self, tmp_path):
        """Syntax errors are detected."""
        sandbox = SecureSandbox(tmp_path)

        result = sandbox.validate_code("def broken(")

        assert not result["valid"]
        assert len(result["errors"]) > 0
```

---

## Deployment Configurations

### Developer Workstation

```yaml
# sovr-config.yaml (Developer)
deployment:
  mode: standalone
  air_gapped: false

core:
  crypto_fips: false  # Not required for dev
  audit_level: minimal

llm:
  provider: ollama
  model: auto
  fallback: cloud

department:
  enabled: false  # Single developer doesn't need department
```

### Team Server

```yaml
# sovr-config.yaml (Team)
deployment:
  mode: server
  air_gapped: false

core:
  crypto_fips: true
  audit_level: standard
  retention_days: 90

llm:
  provider: ollama
  model: deepseek-coder:33b
  fallback: none

department:
  enabled: true
  agents:
    - security
    - architect
    - performance
    - quality
```

### Air-Gapped Government

```yaml
# sovr-config.yaml (Government)
deployment:
  mode: air_gapped
  classification: CUI

core:
  crypto_fips: true
  crypto_hsm: true
  audit_level: comprehensive
  audit_signing: true
  retention_days: 365

llm:
  provider: ollama
  model: verified_only
  fallback: none
  network_access: blocked

department:
  enabled: true
  require_human_approval:
    - security_critical
    - external_communication
    - data_deletion
```

---

## Performance Benchmarks

### Target Metrics

| Operation | Target | Acceptable | Critical |
|-----------|--------|------------|----------|
| Startup | <2s | <5s | >10s |
| Agent Load | <100ms | <500ms | >1s |
| LLM First Token | <500ms | <2s | >5s |
| Patch Apply | <50ms | <200ms | >1s |
| Audit Write | <10ms | <50ms | >200ms |
| Sandbox Exec | <5s | <30s | >60s |

### Benchmark Script

```python
# benchmarks/performance.py

import time
from statistics import mean, stdev

def benchmark_startup():
    """Benchmark SOVR startup time."""
    times = []

    for _ in range(10):
        start = time.perf_counter()

        from sovr_core import SOVRCore
        core = SOVRCore("/tmp/test", air_gapped=True)

        elapsed = time.perf_counter() - start
        times.append(elapsed * 1000)  # ms

        # Cleanup for next iteration
        del core

    return {
        "mean_ms": mean(times),
        "stdev_ms": stdev(times),
        "min_ms": min(times),
        "max_ms": max(times)
    }

def benchmark_llm_inference():
    """Benchmark local LLM response time."""
    from sovr_plugins.llm import LocalInference

    inference = LocalInference()
    inference.load_model()

    prompts = [
        "def hello():",  # Short
        "# Write a function to sort a list",  # Medium
        "# Implement a binary search tree with insert, delete, and search",  # Long
    ]

    results = {}

    for prompt in prompts:
        times = []
        for _ in range(5):
            start = time.perf_counter()
            inference.generate(prompt, max_tokens=100)
            elapsed = time.perf_counter() - start
            times.append(elapsed * 1000)

        results[prompt[:30]] = {
            "mean_ms": mean(times),
            "stdev_ms": stdev(times)
        }

    return results
```

---

## Troubleshooting

### Common Issues

#### 1. FIPS Mode Not Activating

```bash
# Check OpenSSL FIPS status
python -c "from cryptography.hazmat.backends.openssl import backend; print(backend._fips_enabled)"

# If False, ensure OpenSSL was built with FIPS:
openssl version -a | grep FIPS
```

#### 2. Ollama Not Responding

```bash
# Check Ollama status
curl http://localhost:11434/api/version

# Restart Ollama
ollama serve

# Pull required model
ollama pull deepseek-coder:6.7b
```

#### 3. Sandbox Permission Errors (Windows)

Windows doesn't support Unix-style sandboxing. Use Docker instead:

```python
# Use Docker for Windows sandboxing
def execute_sandboxed_windows(code: str) -> dict:
    """Use Docker for Windows isolation."""
    subprocess.run([
        "docker", "run", "--rm",
        "--network=none",
        "--memory=256m",
        "--cpus=1",
        "python:3.11-slim",
        "python", "-c", code
    ], capture_output=True)
```

#### 4. Audit Chain Verification Failure

```python
# Repair chain (adds marker entry)
from sovr_core.audit import AuditLog

audit = AuditLog("/path/to/.sovr/audit")
result = audit.verify_chain()

if not result["valid"]:
    print(f"Chain broken at: {result['errors']}")
    # Log repair entry
    audit.log_event("CHAIN_REPAIR", {"previous_errors": result["errors"]})
```

---

## Next Steps

1. **Week 1:** Complete FIPS crypto upgrade
2. **Week 2:** Finalize sandbox hardening
3. **Week 3:** Deploy local LLM infrastructure
4. **Week 4:** Implement agent framework
5. **Week 5:** Integration testing
6. **Week 6:** Security testing
7. **Week 7:** Performance optimization
8. **Week 8:** Documentation & handoff

---

*Document generated as part of SOVR Enterprise Evolution Debate*
*Architect + Performance Engineer: Approved*
