#!/usr/bin/env python3
"""
dev_agent_coordinator.py v3.1 - MODEL-3 NUCLEAR CLUSTER (NODE A)

Cluster architecture
--------------------
A = DevAgentNuclear        (this file, primary orchestrator)
B = dev_nuclear.py         (mirror agent)
C = nuclear_dev.py         (quorum controller / arbiter)

Goals:
- Preserve Dev-Nuclear capabilities:
  * CodebaseIndexer
  * ContextBuilder
  * LLMCaller
  * PatchParser + patcher.py
  * ProjectMemory (+ TechnicalMemory-ready)
  * TemporalIntelligence
  * OracleAnalyzer
  * ExpertAssistant
  * ImpactAnalyzer
  * ExecutionSimulator
  * RepoOrganizer-ready hooks
  * Full interactive CLI

- Extend to a MODEL-3 cluster:
  * A ⇄ B symmetric patching, mediated by C
  * All core-file updates go through:
        index → context → LLM → memory → simulation → quorum → patch
  * C acts as safe-swap arbiter and cluster health monitor
  * If simulations fail → block
  * If quorum rejects → block
  * All behavior remains offline-first and sandboxed

Hardening notes:
- Quiet mode for RPC/health checks:
    python dev_agent_coordinator.py --cluster-health
  MUST emit only a single JSON object, no banners or extra logs.
- Atomic JSON writes for cluster_state.json.
- Per-node JSONL heartbeat logs, written safely to:
    .devforge/cluster/A.jsonl
- No network access, no dynamic eval of untrusted input.
"""

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Make local "app" package importable if present
APP_PATH = Path(__file__).parent / "app"
if APP_PATH.exists():
    sys.path.insert(0, str(APP_PATH))

# Core components
from codebase_indexer import CodebaseIndexer
from context_builder import ContextBuilder
from LLM_caller import LLMCaller
from patch_parser import PatchParser
from project_memory import ProjectMemory

# Nuclear arsenal (optional but expected in SOVR)
try:
    # NOTE: file is named temporal_inteligence.py in this project
    from temporal_inteligence import TemporalIntelligence  # type: ignore

    TEMPORAL_AVAILABLE = True
except ImportError:
    TEMPORAL_AVAILABLE = False
    TemporalIntelligence = None  # type: ignore

try:
    from oracle_analyzer import OracleAnalyzer  # type: ignore

    ORACLE_AVAILABLE = True
except ImportError:
    ORACLE_AVAILABLE = False
    OracleAnalyzer = None  # type: ignore

try:
    from expert_assistant import ExpertAssistant  # type: ignore

    EXPERT_AVAILABLE = True
except ImportError:
    EXPERT_AVAILABLE = False
    ExpertAssistant = None  # type: ignore

try:
    from impact_analyzer import ImpactAnalyzer  # type: ignore

    IMPACT_AVAILABLE = True
except ImportError:
    IMPACT_AVAILABLE = False
    ImpactAnalyzer = None  # type: ignore

try:
    from execution_simulator import ExecutionSimulator  # type: ignore

    SIMULATOR_AVAILABLE = True
except ImportError:
    SIMULATOR_AVAILABLE = False
    ExecutionSimulator = None  # type: ignore

# Optional, but cluster-ready
try:
    # PII-free technical memory grid, if wired
    from memory import TechnicalMemory  # type: ignore
except Exception:
    TechnicalMemory = None  # type: ignore

try:
    from repo_organizer import RepoOrganizer  # type: ignore
except Exception:
    RepoOrganizer = None  # type: ignore


# ---------------------------------------------------------------------------
# Cluster metadata models
# ---------------------------------------------------------------------------


@dataclass
class ClusterNodeState:
    """Lightweight health snapshot for a cluster node."""

    id: str
    role: str
    script: str
    status: str
    last_heartbeat: float
    capabilities: Dict[str, bool]
    note: str = ""


@dataclass
class ClusterState:
    """Persistent cluster state stored in .devforge/cluster_state.json."""

    version: str
    primary: str
    nodes: Dict[str, Dict[str, Any]]
    last_updated: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# DevAgentNuclear – Node A (primary orchestrator)
# ---------------------------------------------------------------------------


class DevAgentNuclear:
    """
    MODEL-3 primary node (Node A).

    Responsibilities:
    - Normal Dev-Nuclear orchestration for the project.
    - Cluster bootstrap + health monitoring.
    - Safe-swap coordination.
    - Quorum enforcement when patches target core cluster files.

    Quiet mode:
    - When quiet=True, no user-facing prints are emitted.
    - Used for RPC-style calls such as --cluster-health.
    """

    # Core cluster files guarded by quorum
    CORE_CLUSTER_FILES = {
        "dev_agent_coordinator.py",
        "dev_nuclear.py",
        "nuclear_dev.py",
    }

    def __init__(
        self,
        project_root: str = ".",
        llm_provider: str = "gpt",
        enable_all: bool = True,
        node_id: str = "A",
        quiet: bool = False,
    ) -> None:
        self.root = Path(project_root).resolve()
        self.node_id = node_id.upper()
        self.node_role = "primary"  # for this file
        self.quiet = quiet

        # ------------------------------------------------------------------
        # Core components
        # ------------------------------------------------------------------
        self.indexer = CodebaseIndexer(str(self.root))
        self.memory = ProjectMemory(str(self.root))
        self.context_builder = ContextBuilder(self.indexer)
        self.llm = LLMCaller(provider=llm_provider)
        self.parser = PatchParser()

        # Optional grid memory (technical, PII-free)
        self.tech_memory: Optional[TechnicalMemory] = None
        if TechnicalMemory is not None:
            try:
                self.tech_memory = TechnicalMemory(str(self.root))
            except Exception:
                self.tech_memory = None

        # Repo organizer hook (not used by default CLI, but ready)
        self.repo_organizer = RepoOrganizer(self.root) if RepoOrganizer else None

        # Nuclear arsenal components
        self.temporal: Optional[TemporalIntelligence] = None
        self.oracle: Optional[OracleAnalyzer] = None
        self.expert: Optional[ExpertAssistant] = None
        self.impact: Optional[ImpactAnalyzer] = None
        self.simulator: Optional[ExecutionSimulator] = None

        if enable_all:
            self._initialize_nuclear_features()

        # ------------------------------------------------------------------
        # Cluster state / logging
        # ------------------------------------------------------------------
        self.devforge_dir = self.root / ".devforge"
        self.devforge_dir.mkdir(exist_ok=True)

        self.cluster_dir = self.devforge_dir / "cluster"
        self.cluster_dir.mkdir(exist_ok=True)

        # Per-node JSONL log (heartbeat/events)
        self.cluster_log_path = self.cluster_dir / f"{self.node_id}.jsonl"

        self.cluster_state_path = self.devforge_dir / "cluster_state.json"
        self.cluster_state = self._bootstrap_cluster_state()

        # Initial heartbeat event to ensure A.jsonl exists and is non-empty
        self._record_cluster_event(
            event_type="node_initialized",
            data={"enable_all": enable_all, "quiet": self.quiet},
        )

        # ------------------------------------------------------------------
        # Initial indexing + memory status (skipped in quiet mode)
        # ------------------------------------------------------------------
        if not self.quiet:
            self._print(f"📁 Project root: {self.root}")
            self._print("📚 Indexing codebase...")
            try:
                self.indexer.index()
                stats = self.indexer.get_stats()
                self._print(
                    f"✅ Indexed {stats['total_files']} files "
                    f"({stats['total_lines']:,} lines)"
                )
            except Exception as exc:
                self._print(f"⚠️  Indexing failed: {exc}")

            try:
                mstats = self.memory.get_stats()
                self._print(
                    "🧠 Project memory loaded: "
                    f"{mstats.get('patterns', 0)} patterns, "
                    f"{mstats.get('decisions', 0)} decisions, "
                    f"{mstats.get('corrections', 0)} corrections, "
                    f"{mstats.get('preferences', 0)} preferences",
                )
            except Exception as exc:
                self._print(f"⚠️  Failed to load ProjectMemory stats: {exc}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _print(self, message: str) -> None:
        """Respect quiet mode for any CLI-facing output."""
        if not self.quiet:
            print(message)

    def _atomic_write_json(self, path: Path, payload: Dict[str, Any]) -> None:
        """
        Atomically write a JSON object to disk.

        This prevents torn writes for cluster_state.json.
        """
        tmp_path = path.with_suffix(path.suffix + ".tmp")
        try:
            tmp_path.write_text(
                json.dumps(payload, indent=2),
                encoding="utf-8",
            )
            tmp_path.replace(path)
        finally:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except Exception:
                    # Best-effort cleanup; do not crash coordinator.
                    pass

    def _append_jsonl_event(self, path: Path, event: Dict[str, Any]) -> None:
        """
        Append a single JSON event as a line to the given JSONL file.

        This is as atomic as the underlying filesystem guarantees for append.
        Ensures that .devforge/cluster/A.jsonl is never blank once initialized.
        """
        event_line = json.dumps(event, separators=(",", ":")) + "\n"
        try:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(event_line)
                fh.flush()
        except Exception:
            # Never allow logging failures to break cluster or CLI flow.
            pass

    def _record_cluster_event(self, event_type: str, data: Optional[Dict[str, Any]] = None) -> None:
        """
        Record a cluster event to this node's JSONL log.

        Used for heartbeats, quorum decisions, and primary swaps.
        """
        event = {
            "ts": time.time(),
            "node": self.node_id,
            "role": self.node_role,
            "event": event_type,
            "data": data or {},
        }
        self._append_jsonl_event(self.cluster_log_path, event)

    # ------------------------------------------------------------------
    # Nuclear feature initialization
    # ------------------------------------------------------------------

    def _initialize_nuclear_features(self) -> None:
        """Initialize Temporal, Oracle, Expert, Impact, Simulator."""
        if TEMPORAL_AVAILABLE:
            try:
                self.temporal = TemporalIntelligence(str(self.root))
                self._print("✅ Temporal Intelligence online")
            except Exception as e:
                self.temporal = None
                self._print(f"⚠️  Failed to initialize Temporal Intelligence: {e}")

        if ORACLE_AVAILABLE:
            try:
                self.oracle = OracleAnalyzer(str(self.root))
                self._print("✅ Oracle Analyzer online")
            except Exception as e:
                self.oracle = None
                self._print(f"⚠️  Failed to initialize Oracle Analyzer: {e}")

        if EXPERT_AVAILABLE:
            try:
                self.expert = ExpertAssistant(str(self.root), self.memory, self.temporal)
                self._print("✅ Expert Assistant online")
            except Exception as e:
                self.expert = None
                self._print(f"⚠️  Failed to initialize Expert Assistant: {e}")

        if IMPACT_AVAILABLE:
            try:
                self.impact = ImpactAnalyzer(str(self.root))
                self._print("✅ Impact Analyzer online")
            except Exception as e:
                self.impact = None
                self._print(f"⚠️  Failed to initialize Impact Analyzer: {e}")

        if SIMULATOR_AVAILABLE:
            try:
                self.simulator = ExecutionSimulator(str(self.root))
                self._print("✅ Execution Simulator online")
            except Exception as e:
                self.simulator = None
                self._print(f"⚠️  Failed to initialize Execution Simulator: {e}")

    # ------------------------------------------------------------------
    # Cluster bootstrap + state management
    # ------------------------------------------------------------------

    def _bootstrap_cluster_state(self) -> ClusterState:
        """
        Ensure .devforge/cluster_state.json exists and is well-formed.

        Node layout:
            A: dev_agent_coordinator.py (primary)
            B: dev_nuclear.py          (mirror)
            C: nuclear_dev.py          (arbiter)
        """
        if self.cluster_state_path.exists():
            try:
                data = json.loads(self.cluster_state_path.read_text(encoding="utf-8"))
                state = ClusterState(
                    version=data.get("version", "3.0"),
                    primary=data.get("primary", "A"),
                    nodes=data.get("nodes", {}),
                    last_updated=data.get("last_updated", time.time()),
                )
                return state
            except Exception as exc:
                # Fall through to clean re-bootstrap
                self._print(f"⚠️  Corrupt cluster_state.json; rebuilding: {exc}")

        nodes = {
            "A": {
                "role": "primary",
                "script": "dev_agent_coordinator.py",
                "name": "DevAgentNuclear",
            },
            "B": {
                "role": "mirror",
                "script": "dev_nuclear.py",
                "name": "DevNuclearMirror",
            },
            "C": {
                "role": "arbiter",
                "script": "nuclear_dev.py",
                "name": "DevClusterArbiter",
            },
        }
        state = ClusterState(
            version="3.1",
            primary="A",
            nodes=nodes,
            last_updated=time.time(),
        )
        self._save_cluster_state(state)
        self._record_cluster_event("cluster_state_bootstrap", {"state": state.to_dict()})
        return state

    def _save_cluster_state(self, state: Optional[ClusterState] = None) -> None:
        """Persist ClusterState atomically."""
        if state is None:
            state = self.cluster_state
        state.last_updated = time.time()
        self._atomic_write_json(self.cluster_state_path, state.to_dict())
        self._record_cluster_event("cluster_state_updated", {"state": state.to_dict()})

    # ------------------------------------------------------------------
    # Cluster health + quorum
    # ------------------------------------------------------------------

    def _local_node_capabilities(self) -> Dict[str, bool]:
        """Snapshot of A's capability surface for health + regression checks."""
        return {
            "indexer": self.indexer is not None,
            "memory": self.memory is not None,
            "context_builder": self.context_builder is not None,
            "llm": self.llm is not None,
            "temporal": self.temporal is not None,
            "oracle": self.oracle is not None,
            "expert": self.expert is not None,
            "impact": self.impact is not None,
            "simulator": self.simulator is not None,
        }

    def _probe_peer(self, node_id: str, meta: Dict[str, Any]) -> ClusterNodeState:
        """
        Probe B or C via their script if possible.

        Contract (for peers):
            python <script> --cluster-health
        should print a single JSON object with keys:
            status, capabilities (dict), note
        """
        script = meta.get("script", "")
        script_path = self.root / script

        base_state = ClusterNodeState(
            id=node_id,
            role=meta.get("role", "unknown"),
            script=script,
            status="offline",
            last_heartbeat=time.time(),
            capabilities={},
            note="",
        )

        if not script_path.exists():
            base_state.note = "Script not found"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "script_missing"},
            )
            return base_state

        try:
            proc = subprocess.run(
                [sys.executable, str(script_path), "--cluster-health"],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                timeout=10,
            )
        except Exception as e:
            base_state.note = f"Probe failed: {e}"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "subprocess_error", "error": str(e)},
            )
            return base_state

        stdout = proc.stdout.strip()
        if proc.returncode != 0 or not stdout:
            base_state.note = "Health command non-zero or empty output"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "bad_exit_or_empty", "stdout": stdout},
            )
            return base_state

        try:
            payload = json.loads(stdout)
            base_state.status = payload.get("status", "unknown")
            base_state.capabilities = payload.get("capabilities", {})
            base_state.note = payload.get("note", "")
            self._record_cluster_event(
                "peer_probe_success",
                {"node": node_id, "payload": payload},
            )
        except Exception as e:
            base_state.note = f"Invalid JSON from peer: {e}"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "invalid_json", "error": str(e)},
            )

        return base_state

    def get_cluster_health(self) -> Dict[str, ClusterNodeState]:
        """Return health snapshot for A/B/C."""
        states: Dict[str, ClusterNodeState] = {}

        # Local node
        states[self.node_id] = ClusterNodeState(
            id=self.node_id,
            role=self.cluster_state.nodes.get(self.node_id, {}).get("role", "primary"),
            script="dev_agent_coordinator.py",
            status="healthy",
            last_heartbeat=time.time(),
            capabilities=self._local_node_capabilities(),
            note="online",
        )

        # Peers
        for nid, meta in self.cluster_state.nodes.items():
            if nid == self.node_id:
                continue
            states[nid] = self._probe_peer(nid, meta)

        self._record_cluster_event(
            "cluster_health_snapshot",
            {
                "states": {
                    nid: {
                        "id": st.id,
                        "role": st.role,
                        "script": st.script,
                        "status": st.status,
                        "last_heartbeat": st.last_heartbeat,
                        "capabilities": st.capabilities,
                        "note": st.note,
                    }
                    for nid, st in states.items()
                }
            },
        )

        return states

    def print_cluster_status(self) -> None:
        """Pretty-print cluster health."""
        self._print("\n🌐 MODEL-3 NUCLEAR CLUSTER STATUS")
        self._print("=================================")
        self._print(f"Active primary: {self.cluster_state.primary}")
        states = self.get_cluster_health()
        for nid in sorted(states.keys()):
            st = states[nid]
            primary_flag = " (PRIMARY)" if nid == self.cluster_state.primary else ""
            self._print(f"\nNode {nid}{primary_flag}")
            self._print(f"  Role:   {st.role}")
            self._print(f"  Script: {st.script}")
            self._print(f"  Status: {st.status}")
            if st.capabilities:
                caps = ", ".join(
                    [k for k, v in st.capabilities.items() if v]
                ) or "none"
                self._print(f"  Capabilities: {caps}")
            if st.note:
                self._print(f"  Note: {st.note}")

    def safe_swap_primary(self, target_node: str) -> None:
        """
        Request a primary swap to B or C.

        Rules:
        - Target must exist in cluster_state.nodes.
        - Target must report status 'healthy'.
        - If arbiter C is online, its vote is consulted (hook for richer logic).
        """
        target_node = target_node.upper()
        if target_node not in self.cluster_state.nodes:
            self._print(
                f"❌ Unknown node '{target_node}'. "
                f"Valid: {list(self.cluster_state.nodes.keys())}"
            )
            return

        if target_node == self.cluster_state.primary:
            self._print(f"ℹ️  Node {target_node} is already primary.")
            return

        health = self.get_cluster_health()
        target_state = health.get(target_node)
        if not target_state or target_state.status != "healthy":
            self._print(f"❌ Cannot promote {target_node}: node not healthy.")
            return

        # If arbiter exists, try to get an explicit vote.
        arbiter = health.get("C")
        if arbiter and arbiter.status == "healthy":
            # For now, assume arbiter approves; later, C can implement richer policy.
            self._print("🧮 Arbiter C online – assuming approval for safe swap.")

        self.cluster_state.primary = target_node
        self._save_cluster_state()
        self._record_cluster_event(
            "primary_swapped", {"primary": target_node, "by": self.node_id}
        )
        self._print(f"✅ Cluster primary switched to node {target_node}")

    def _extract_target_files(self, patches: List[str]) -> List[str]:
        """Pull 'file: <path>' headers out of patch blocks."""
        targets: List[str] = []
        for block in patches:
            for line in block.splitlines():
                if line.strip().lower().startswith("file:"):
                    path = line.split(":", 1)[1].strip()
                    if path and path not in targets:
                        targets.append(path)
                    break
        return targets

    def _cluster_quorum_for_core_update(
        self,
        target_files: List[str],
        simulation_success: bool,
    ) -> bool:
        """
        Quorum logic for core-file updates.

        Policy:
        - If simulation failed → hard block.
        - If simulation passed:
            * A votes YES.
            * If C is healthy, assume C votes YES for now (implementation hook).
            * If C is offline, allow but log degraded mode.
        """
        core_targets = [f for f in target_files if Path(f).name in self.CORE_CLUSTER_FILES]
        if not core_targets:
            return True

        self._print("\n🛡️  Core cluster files targeted:")
        for t in core_targets:
            self._print(f"   • {t}")

        if not simulation_success:
            self._record_cluster_event(
                "core_update_blocked",
                {"reason": "simulation_failed", "targets": core_targets},
            )
            self._print("❌ Simulation failed – core update automatically blocked.")
            return False

        health = self.get_cluster_health()
        arbiter = health.get("C")

        if arbiter and arbiter.status == "healthy":
            self._record_cluster_event(
                "core_update_quorum_pass",
                {"mode": "A+C", "targets": core_targets},
            )
            self._print("🧮 Arbiter C present – quorum assumed (A + C).")
            return True

        self._record_cluster_event(
            "core_update_quorum_degraded",
            {"mode": "A_only", "targets": core_targets},
        )
        self._print(
            "⚠️  Arbiter C offline or unknown. Proceeding in degraded single-node mode.\n"
            "    Core update allowed ONLY because simulation passed; manually review changes."
        )
        return True

    # ------------------------------------------------------------------
    # Core workflow
    # ------------------------------------------------------------------

    def process_request(
        self,
        request: str,
        simulate: bool = True,
        analyze_impact: bool = True,
    ) -> None:
        """Process a development request using the full nuclear pipeline."""
        self._print(f"\n🎯 Request: {request}")

        # RAW PATCH MODE detection – for debugging only
        raw_patch_mode = any(
            token in request
            for token in ("RAW_PATCH_MODE", "RAW_DUMP", "PRINT_PATCHES_ONLY")
        )

        # 1) Find relevant files
        self._print("\n🔎 Locating relevant files...")
        relevant_files = self.indexer.find_relevant_files(request, max_files=20)
        for f in relevant_files:
            self._print(f"  • {f}")

        # 2) Build base context
        self._print("\n🧱 Building context...")
        base_prompt = self.context_builder.build_prompt(request, relevant_files)

        temporal_context = ""
        if self.temporal:
            temporal_context = self.temporal.get_context_for_task(request)

        memory_context = self.memory.get_context_for_llm()
        oracle_context = ""
        if self.oracle:
            oracle_report = self.oracle.run_full_analysis()
            oracle_context = self.oracle.format_for_prompt(oracle_report)

        enhanced_prompt = (
            f"{base_prompt}\n\n"
            "PROJECT MEMORY:\n"
            f"{memory_context}\n\n"
            f"{temporal_context}\n\n"
            f"{oracle_context}\n\n"
            "Follow the project decisions and patterns above exactly.\n"
        )

        tokens = self.context_builder.estimate_tokens(request, relevant_files)
        self._print(f"✅ Estimated context size: {tokens['total_tokens']} tokens")

        # 3) Generate patches
        self._print("\n🤖 Generating patches via LLM...")
        llm_response = self.llm.generate_patches(enhanced_prompt)

        # 4) Parse patches
        self._print("📋 Parsing patches...")
        patches = self.parser.parse_llm_response(llm_response)
        self._print(f"✅ Extracted {len(patches)} patch block(s)")

        if not patches:
            self._print("\n❌ No patches generated. Raw LLM response follows:\n")
            if not self.quiet:
                print(llm_response)
            return

        # 5) Apply learned patterns from ProjectMemory
        self._print("\n🧠 Applying learned project patterns...")
        patched_with_memory: List[str] = []
        for patch in patches:
            transformed, ai_block, human_block, file_path = self._apply_memory_to_patch(
                patch
            )
            patched_with_memory.append(transformed)

            if ai_block != human_block and file_path:
                self.memory.record_correction(
                    file_path=file_path,
                    ai_code=ai_block,
                    human_code=human_block,
                    context=request,
                )

        # Optionally feed into TechnicalMemory as an experiment/pattern source
        if self.tech_memory:
            try:
                self.tech_memory.store_pattern(
                    wrong="\n\n".join(patches),
                    correct="\n\n".join(patched_with_memory),
                    context=request,
                    reason="LLM patches transformed by ProjectMemory patterns",
                    category="patching",
                )
            except Exception:
                # grid is best-effort; never break the core flow
                pass

        # RAW PATCH MODE: print and exit before sim/apply
        if raw_patch_mode:
            self._print("\n🔎 RAW PATCH MODE — printing patches only (no sim, no apply).")
            if not self.quiet:
                for i, p in enumerate(patched_with_memory, 1):
                    print(f"\n===== PATCH {i} =====\n{p}\n")
            return

        # 6) Simulate changes
        sim_success = True
        if simulate and self.simulator:
            self._print("\n🧪 Simulating changes in sandbox...")
            sim_result = self.simulator.simulate_changes(patched_with_memory)
            if not self.quiet:
                print(self.simulator.format_result(sim_result))
            sim_success = bool(getattr(sim_result, "success", True))
        elif simulate:
            self._print("⚠️  No simulator available; skipping simulation.")
            sim_success = True

        # 7) Optional impact analysis
        if analyze_impact and self.impact:
            self._print("\n📈 Running impact analysis for changed files...")
            target_files = self._extract_target_files(patched_with_memory)
            for path in target_files:
                report = self.impact.analyze_change(path)
                if not self.quiet:
                    print(self.impact.format_report(report))

        # 8) Cluster quorum for core files
        target_files = self._extract_target_files(patched_with_memory)
        if not self._cluster_quorum_for_core_update(target_files, sim_success):
            self._print(
                "\n🛑 Cluster quorum rejected core update. No patches were applied."
            )
            return

        # 9) Apply patches
        self._print("\n🔧 Applying patches to filesystem...")
        success = self._apply_patches(patched_with_memory)

        if success:
            self._print("\n✅ Validating Python syntax across project...")
            self._validate()
            self._print("\n✅ Request completed successfully.")
        else:
            self._print("\n❌ Patcher failed; request not fully applied.")

    # ------------------------------------------------------------------
    # Memory-aware patch transformation
    # ------------------------------------------------------------------

    def _apply_memory_to_patch(
        self,
        patch_text: str,
    ) -> Tuple[str, str, str, str]:
        """
        Replace the code section inside a patch block using ProjectMemory patterns.

        Preserves the patch header and metadata while rewriting the code region
        between the first and second '---' delimiters.
        """
        lines = patch_text.splitlines()
        file_path = ""

        for line in lines:
            if line.startswith("file:"):
                file_path = line.split(":", 1)[1].strip()
                break

        start_idx: Optional[int] = None
        end_idx: Optional[int] = None

        for i, line in enumerate(lines):
            if line.strip() == "---":
                if start_idx is None:
                    start_idx = i
                elif end_idx is None:
                    end_idx = i
                    break

        if start_idx is None or end_idx is None or end_idx <= start_idx:
            return patch_text, "", "", file_path

        code_lines = lines[start_idx + 1 : end_idx]
        original_code = "\n".join(code_lines)
        transformed_code = self.memory.apply_patterns(original_code)

        if transformed_code == original_code:
            return patch_text, original_code, transformed_code, file_path

        new_lines = (
            lines[: start_idx + 1]
            + transformed_code.splitlines()
            + lines[end_idx:]
        )
        new_patch = "\n".join(new_lines)
        return new_patch, original_code, transformed_code, file_path

    # ------------------------------------------------------------------
    # Patch application + validation
    # ------------------------------------------------------------------

    def _apply_patches(self, patches: List[str]) -> bool:
        """Invoke patcher.py in a sandboxed subprocess."""
        patch_text = "\n\n".join(patches)

        # Preferred candidates; we also scan recursively as a fallback.
        patcher_candidates = [
            self.root / "patcher.py",
            self.root / "scripts" / "patcher.py",
            Path(__file__).parent / "patcher.py",
            Path.cwd() / "patcher.py",
        ]

        # rglob can fail on permission errors; ignore those.
        try:
            for candidate in self.root.rglob("patcher.py"):
                patcher_candidates.append(candidate)
        except Exception:
            pass

        patcher_path: Optional[Path] = None
        seen: set[str] = set()
        for candidate in patcher_candidates:
            c_str = str(candidate.resolve())
            if c_str in seen:
                continue
            seen.add(c_str)
            if candidate.exists():
                patcher_path = candidate
                break

        if not patcher_path:
            self._print("❌ patcher.py not found anywhere in project tree.")
            return False

        self._print(f"🔧 Using patcher at: {patcher_path}")

        try:
            proc = subprocess.Popen(
                [sys.executable, str(patcher_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(self.root),
            )
            stdout, stderr = proc.communicate(input=patch_text, timeout=60)

            if stdout and not self.quiet:
                print(stdout)

            if proc.returncode != 0:
                self._print("\n❌ Patcher exited with non-zero status:")
                if not self.quiet:
                    print(stderr)
                return False

            return True

        except subprocess.TimeoutExpired:
            self._print("❌ Patcher timed out; no changes were applied.")
            try:
                proc.kill()  # type: ignore[has-type]
            except Exception:
                pass
            return False
        except Exception as e:
            self._print(f"❌ Error running patcher: {e}")
            return False

    def _validate(self) -> None:
        """Run 'python -m py_compile' over all .py files to catch syntax errors."""
        py_files = list(self.root.rglob("*.py"))
        errors: List[Tuple[Path, str]] = []

        for py in py_files:
            result = subprocess.run(
                [sys.executable, "-m", "py_compile", str(py)],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                errors.append((py, result.stderr))

        if not errors:
            self._print("✅ All Python files compiled successfully.")
            return

        self._print("⚠️  Some files failed compilation:")
        if not self.quiet:
            for path, err in errors:
                print(f"\nFile: {path}\n{err}")

    # ------------------------------------------------------------------
    # Additional nuclear features
    # ------------------------------------------------------------------

    def run_oracle_analysis(self) -> None:
        if not self.oracle:
            self._print("❌ Oracle Analyzer not available.")
            return

        self._print("\n🔮 Running Oracle Analyzer across codebase...")
        report = self.oracle.run_full_analysis()
        if not self.quiet:
            print(self.oracle.format_report(report))

    def show_temporal_stats(self) -> None:
        if not self.temporal:
            self._print("❌ Temporal Intelligence not available.")
            return

        stats = self.temporal.get_stats()
        self._print("\n🕰️  Temporal Intelligence Stats:")
        self._print(f"  Total commits: {stats.get('total_commits', 0)}")
        self._print(f"  Contributors: {stats.get('contributors', 0)}")
        self._print(f"  Bug predictions: {stats.get('bug_predictions', 0)}")
        self._print(f"  High-risk files: {stats.get('high_risk_files', 0)}")

        if stats.get("bug_predictions", 0) > 0 and not self.quiet:
            print("\n🔮 Predicted bug hotspots:")
            for i, pred in enumerate(self.temporal.predict_future_bugs()[:5], 1):
                print(f"\n{i}. {pred.file_path}")
                print(f"   Confidence: {pred.confidence:.0%}")
                print(f"   Reason: {pred.reasoning}")

    def generate_onboarding(self, task: str) -> None:
        if not self.expert:
            self._print("❌ Expert Assistant not available.")
            return

        guide = self.expert.generate_onboarding_guide(task)
        if not self.quiet:
            print("\n" + self.expert.format_guide(guide))

    def analyze_impact(self, file_path: str) -> None:
        if not self.impact:
            self._print("❌ Impact Analyzer not available.")
            return

        report = self.impact.analyze_change(file_path)
        self._print("\n📈 Impact Analysis:")
        if not self.quiet:
            print(self.impact.format_report(report))

    # ------------------------------------------------------------------
    # CLI / interactive mode
    # ------------------------------------------------------------------

    def interactive_mode(self) -> None:
        """Rich REPL for Dev-Nuclear + cluster controls."""
        self._print("\n🚀 Dev-Nuclear interactive mode")
        self._print("Commands:")
        self._print("  request <task>         - Run full nuclear pipeline")
        self._print("  reindex                - Rebuild codebase index")
        self._print("  status                 - Show basic project stats")
        self._print("  oracle                 - Run Oracle Analyzer")
        self._print("  predict                - Show Temporal Intelligence stats")
        self._print("  onboard <task>         - Generate onboarding guide")
        self._print("  impact <path>          - Analyze impact of changing a file")
        self._print("")
        self._print("Cluster commands:")
        self._print("  cluster                - Show cluster status")
        self._print("  cluster swap <node>    - Swap primary to node (A/B/C)")
        self._print("")
        self._print("Memory commands:")
        self._print("  memory                 - Show ProjectMemory stats")
        self._print("  decision               - Add architectural decision")
        self._print("  prefer <k> <v>         - Set preference")
        self._print("")
        self._print("  quit                   - Exit\n")

        while True:
            try:
                command = input("\ndev-nuclear> ").strip()

                if command.startswith("request "):
                    req = command[len("request ") :]
                    self.process_request(req)

                elif command == "reindex":
                    self.indexer.index()
                    stats = self.indexer.get_stats()
                    self._print(
                        f"✅ Reindexed {stats['total_files']} files "
                        f"({stats['total_lines']:,} lines)"
                    )

                elif command == "status":
                    stats = self.indexer.get_stats()
                    self._print("\nProject status:")
                    self._print(f"  Files: {stats['total_files']}")
                    self._print(f"  Lines: {stats['total_lines']:,}")
                    self._print(f"  Classes: {stats['total_classes']}")
                    self._print(f"  Functions: {stats['total_functions']}")

                elif command == "oracle":
                    self.run_oracle_analysis()

                elif command == "predict":
                    self.show_temporal_stats()

                elif command.startswith("onboard "):
                    task = command[len("onboard ") :]
                    self.generate_onboarding(task)

                elif command.startswith("impact "):
                    file_path = command[len("impact ") :]
                    self.analyze_impact(file_path)

                # Cluster controls
                elif command == "cluster":
                    self.print_cluster_status()

                elif command.startswith("cluster swap "):
                    node = command.split(maxsplit=2)[-1]
                    self.safe_swap_primary(node)

                # Memory operations
                elif command == "memory":
                    mstats = self.memory.get_stats()
                    self._print("\nMemory stats:")
                    self._print(f"  Patterns: {mstats.get('patterns', 0)}")
                    self._print(
                        "  High-confidence patterns: "
                        f"{mstats.get('high_confidence_patterns', 0)}"
                    )
                    self._print(f"  Decisions: {mstats.get('decisions', 0)}")
                    self._print(f"  Corrections: {mstats.get('corrections', 0)}")
                    self._print(f"  Preferences: {mstats.get('preferences', 0)}")

                elif command == "decision":
                    title = input("Title: ")
                    decision = input("Decision: ")
                    reason = input("Reason: ")
                    examples_str = input("Examples (comma-separated): ").strip()
                    tags_str = input("Tags (comma-separated): ").strip()

                    examples = (
                        [x.strip() for x in examples_str.split(",") if x.strip()]
                        if examples_str
                        else []
                    )
                    tags = [t.strip() for t in tags_str.split(",") if t.strip()]

                    decision_id = self.memory.add_decision(
                        title=title,
                        decision=decision,
                        reason=reason,
                        examples=examples,
                        tags=tags,
                    )
                    self._print(f"\n✅ Added decision: {decision_id}")

                elif command.startswith("prefer "):
                    parts = command.split(maxsplit=2)
                    if len(parts) == 3:
                        key = parts[1]
                        raw_value = parts[2]
                        try:
                            # Safe parsing of simple literals instead of eval
                            value = ast.literal_eval(raw_value)
                        except Exception:
                            value = raw_value
                        self.memory.set_preference(key, value)
                        self._print(f"✅ Set preference {key} = {value}")
                    else:
                        self._print("Usage: prefer <key> <value>")

                elif command == "quit":
                    break

                else:
                    self._print("Unknown command")

            except KeyboardInterrupt:
                self._print("\n^C – use 'quit' to exit.")
            except EOFError:
                self._print("\nEOF – exiting.")
                break

    # ------------------------------------------------------------------
    # Minimal cluster-health entry point for peers
    # ------------------------------------------------------------------

    def emit_cluster_health_payload(self) -> None:
        """
        Print a JSON payload describing this node's health.

        This is used when *this* script is invoked with --cluster-health,
        so that B or C can probe A just like we probe them.

        Quiet mode must be enabled when this is used from CLI.
        """
        payload = {
            "status": "healthy",
            "capabilities": self._local_node_capabilities(),
            "note": "DevAgentNuclear primary node",
        }
        # Heartbeat in log, JSON only on stdout.
        self._record_cluster_event("cluster_health_emitted", {"payload": payload})
        sys.stdout.write(json.dumps(payload))
        sys.stdout.flush()


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dev-Nuclear Model-3 Cluster (Node A – primary)"
    )
    parser.add_argument(
        "--root",
        "-r",
        default=".",
        help="Project root directory",
    )
    parser.add_argument(
        "--llm",
        default="gpt",
        help="LLM provider identifier for LLMCaller",
    )
    parser.add_argument(
        "--no-nuclear",
        action="store_true",
        help="Disable advanced nuclear features (Temporal/Oracle/etc.)",
    )
    parser.add_argument(
        "--oracle",
        action="store_true",
        help="Run a one-shot Oracle analysis and exit",
    )
    parser.add_argument(
        "--predict",
        action="store_true",
        help="Show Temporal Intelligence statistics and exit",
    )
    parser.add_argument(
        "--request",
        "-q",
        help="One-shot development request; skips interactive REPL",
    )
    parser.add_argument(
        "--cluster-status",
        action="store_true",
        help="Print cluster status and exit",
    )
    parser.add_argument(
        "--cluster-swap",
        metavar="NODE",
        help="Swap cluster primary to NODE (A/B/C) and exit",
    )
    parser.add_argument(
        "--cluster-health",
        action="store_true",
        help="Emit JSON cluster-health payload for peer probes and exit",
    )

    args = parser.parse_args()

    # Fast path: cluster-health → quiet, JSON-only, minimal footprint.
    if args.cluster_health:
        agent = DevAgentNuclear(
            project_root=args.root,
            llm_provider=args.llm,
            enable_all=False,  # avoid noisy nuclear init in health path
            node_id="A",
            quiet=True,
        )
        agent.emit_cluster_health_payload()
        return

    # Normal interactive / command mode
    agent = DevAgentNuclear(
        project_root=args.root,
        llm_provider=args.llm,
        enable_all=not args.no_nuclear,
        node_id="A",
        quiet=False,
    )

    if args.cluster_status:
        agent.print_cluster_status()
        return

    if args.cluster_swap:
        agent.safe_swap_primary(args.cluster_swap)
        return

    if args.oracle:
        agent.run_oracle_analysis()
        return

    if args.predict:
        agent.show_temporal_stats()
        return

    if args.request:
        agent.process_request(args.request)
        return

    # Default: interactive REPL
    agent.interactive_mode()


if __name__ == "__main__":
    main()
