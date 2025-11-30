#!/usr/bin/env python3
"""
nuclear_dev.py v3.1 - MODEL-3 NUCLEAR CLUSTER (NODE C – HYBRID ARBITER)

Cluster architecture
--------------------
A = DevAgentNuclear        (dev_agent_coordinator.py, primary orchestrator)
B = dev_nuclear.py         (mirror agent)
C = nuclear_dev.py         (this file, arbiter / judge)

This node is intentionally LEAN:

- No LLM orchestration
- No patch generation
- No codebase indexing
- No ProjectMemory / grid patterns
- No execution simulation
- No oracle/expert/impact stacks

Instead, Node C is dedicated to:

- Cluster state ownership (`.devforge/cluster_state.json`)
- Atomic writes and safe updates
- Heartbeat + health aggregation for A/B/C
- JSONL event logging to `.devforge/cluster/C.jsonl`
- Quorum reasoning for core cluster files
- Safe primary swaps (A, B, or C)
- Split-brain avoidance and election logic
- Quiet JSON-only health payloads for RPC:
      python nuclear_dev.py --cluster-health
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Paths and basic setup
# ---------------------------------------------------------------------------

APP_PATH = Path(__file__).parent / "app"
if APP_PATH.exists():
    # Only needed if future arbiter extensions import from app/*
    sys.path.insert(0, str(APP_PATH))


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
# Hybrid Arbiter – DevAgentNuclear (Node C)
# ---------------------------------------------------------------------------


class DevAgentNuclear:
    """
    MODEL-3 arbiter node (HYBRID, LEAN).

    Responsibilities:
    - Own and safeguard the cluster_state.json file.
    - Aggregate health from A/B (and itself) via --cluster-health.
    - Decide and enforce safe primary swaps.
    - Provide quorum / veto logic for core cluster files.
    - Maintain JSONL event log for cluster events.

    Quiet mode:
    - When quiet=True, no user-facing prints are emitted.
    - Used for RPC-style calls such as --cluster-health.
    """

    CORE_CLUSTER_FILES = {
        "dev_agent_coordinator.py",
        "dev_nuclear.py",
        "nuclear_dev.py",
    }

    def __init__(
        self,
        project_root: str = ".",
        node_id: str = "C",
        quiet: bool = False,
    ) -> None:
        self.root = Path(project_root).resolve()
        self.node_id = node_id.upper()
        self.node_role = "arbiter"
        self.quiet = quiet

        # Core directories
        self.devforge_dir = self.root / ".devforge"
        self.devforge_dir.mkdir(exist_ok=True)

        self.cluster_dir = self.devforge_dir / "cluster"
        self.cluster_dir.mkdir(exist_ok=True)

        # Per-node JSONL log (C.jsonl)
        self.cluster_log_path = self.cluster_dir / f"{self.node_id}.jsonl"

        # Cluster state file
        self.cluster_state_path = self.devforge_dir / "cluster_state.json"
        self.cluster_state = self._bootstrap_cluster_state()

        # Ensure at least one heartbeat event exists
        self._record_cluster_event(
            event_type="node_initialized",
            data={"quiet": self.quiet},
        )

        # No heavy indexing / memory / LLM in arbiter; keep this node light.
        if not self.quiet:
            self._print(f"⚖️  Hybrid Arbiter online at: {self.root}")
            self._print("   (No LLM, no patching, cluster-logic only.)")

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
                    # Best-effort cleanup; do not crash arbiter.
                    pass

    def _append_jsonl_event(self, path: Path, event: Dict[str, Any]) -> None:
        """
        Append a single JSON event as a line to the given JSONL file.

        Ensures that .devforge/cluster/C.jsonl is never blank once initialized.
        """
        line = json.dumps(event, separators=(",", ":")) + "\n"
        try:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(line)
                fh.flush()
        except Exception:
            # Never allow logging failures to break cluster or CLI flow.
            pass

    def _record_cluster_event(self, event_type: str, data: Optional[Dict[str, Any]] = None) -> None:
        """Record a cluster event to this node's JSONL log."""
        event = {
            "ts": time.time(),
            "node": self.node_id,
            "role": self.node_role,
            "event": event_type,
            "data": data or {},
        }
        self._append_jsonl_event(self.cluster_log_path, event)

    # ------------------------------------------------------------------
    # Cluster bootstrap + state management
    # ------------------------------------------------------------------

    def _bootstrap_cluster_state(self) -> ClusterState:
        """
        Ensure .devforge/cluster_state.json exists and is well-formed.

        Node layout:
            A: dev_agent_coordinator.py (primary)
            B: dev_nuclear.py          (mirror)
            C: nuclear_dev.py          (arbiter – this file)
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
        self._record_cluster_event(
            "cluster_state_bootstrap",
            {"state": state.to_dict()},
        )
        return state

    def _save_cluster_state(self, state: Optional[ClusterState] = None) -> None:
        """Persist ClusterState atomically and log the update."""
        if state is None:
            state = self.cluster_state
        state.last_updated = time.time()
        self._atomic_write_json(self.cluster_state_path, state.to_dict())
        self._record_cluster_event(
            "cluster_state_updated",
            {"state": state.to_dict()},
        )

    # ------------------------------------------------------------------
    # Capability + health snapshots
    # ------------------------------------------------------------------

    def _local_node_capabilities(self) -> Dict[str, bool]:
        """Snapshot of arbiter's capability surface."""
        return {
            "arbiter": True,
            "cluster_state": True,
            "quorum": True,
            "llm": False,
            "patching": False,
        }

    def _probe_peer(self, node_id: str, meta: Dict[str, Any]) -> ClusterNodeState:
        """
        Probe A or B via their script if possible.

        Contract (for peers):
            python <script> --cluster-health

        Expected peer JSON payload:
        {
          "status": "...",
          "capabilities": { ... },
          "note": "..."
        }
        """
        script = meta.get("script", "")
        script_path = self.root / script

        base = ClusterNodeState(
            id=node_id,
            role=meta.get("role", "unknown"),
            script=script,
            status="offline",
            last_heartbeat=time.time(),
            capabilities={},
            note="",
        )

        if not script_path.exists():
            base.note = "Script not found"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "script_missing"},
            )
            return base

        try:
            proc = subprocess.run(
                [sys.executable, str(script_path), "--cluster-health"],
                cwd=str(self.root),
                capture_output=True,
                text=True,
                timeout=10,
            )
        except Exception as e:
            base.note = f"Probe failed: {e}"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "subprocess_error", "error": str(e)},
            )
            return base

        stdout = proc.stdout.strip()
        if proc.returncode != 0 or not stdout:
            base.note = "Health command non-zero or empty output"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "bad_exit_or_empty", "stdout": stdout},
            )
            return base

        try:
            payload = json.loads(stdout)
            base.status = payload.get("status", "unknown")
            base.capabilities = payload.get("capabilities", {})
            base.note = payload.get("note", "")
            self._record_cluster_event(
                "peer_probe_success",
                {"node": node_id, "payload": payload},
            )
        except Exception as e:
            base.note = f"Invalid JSON from peer: {e}"
            self._record_cluster_event(
                "peer_probe_failed",
                {"node": node_id, "reason": "invalid_json", "error": str(e)},
            )

        return base

    def get_cluster_health(self) -> Dict[str, ClusterNodeState]:
        """Return health snapshot for A/B/C."""
        states: Dict[str, ClusterNodeState] = {}

        # Local node (C)
        states[self.node_id] = ClusterNodeState(
            id=self.node_id,
            role=self.cluster_state.nodes.get(self.node_id, {}).get("role", "arbiter"),
            script="nuclear_dev.py",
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
        self._print("\n🌐 MODEL-3 NUCLEAR CLUSTER STATUS (Node C – arbiter)")
        self._print("====================================================")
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

    # ------------------------------------------------------------------
    # Election and safe-swap logic
    # ------------------------------------------------------------------

    def _choose_best_primary(self, health: Dict[str, ClusterNodeState]) -> str:
        """
        Election policy.

        Simple deterministic preference:
        - Prefer A if healthy.
        - Else prefer B if healthy.
        - Else fall back to C (self).
        """
        order = ["A", "B", "C"]
        for node in order:
            state = health.get(node)
            if state and state.status == "healthy":
                return node
        # If somehow all are unhealthy (from C's perspective), keep existing.
        return self.cluster_state.primary

    def auto_elect_primary(self) -> str:
        """
        Run a health-based primary election and update cluster_state if needed.

        Returns the elected primary node id.
        """
        health = self.get_cluster_health()
        chosen = self._choose_best_primary(health)
        old = self.cluster_state.primary

        if chosen != old:
            self.cluster_state.primary = chosen
            self._save_cluster_state()
            self._record_cluster_event(
                "primary_auto_elected",
                {"old_primary": old, "new_primary": chosen},
            )
            self._print(f"✅ Auto-elected primary: {chosen} (was {old})")
        else:
            self._print(f"ℹ️  Primary remains: {chosen}")

        return chosen

    def safe_swap_primary(self, target_node: str) -> None:
        """
        Explicit primary swap to A, B, or C.

        Rules:
        - Target must exist in cluster_state.nodes.
        - Target must report status 'healthy'.
        - This node (C) acts as final arbiter and event recorder.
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

        self._print("🧮 Arbiter C mediating safe swap between nodes.")
        old = self.cluster_state.primary
        self.cluster_state.primary = target_node
        self._save_cluster_state()
        self._record_cluster_event(
            "primary_swapped",
            {"old_primary": old, "new_primary": target_node},
        )
        self._print(f"✅ Cluster primary switched to node {target_node}")

    # ------------------------------------------------------------------
    # Quorum / veto hooks (for future deeper integration)
    # ------------------------------------------------------------------

    def evaluate_core_update(
        self,
        target_files: List[str],
        simulation_success: bool,
    ) -> bool:
        """
        Arbiter's perspective on whether a core update SHOULD proceed.

        CURRENT: conservative but simple policy:

        - If no core files in the change → TRUE.
        - If simulation failed → FALSE (veto).
        - If simulation passed:
            * C logs quorum approval and returns TRUE.

        NOTE:
        This method is not yet wired into A/B via direct RPC; they currently
        implement local quorum approximations using C's health. This method
        is provided as a stable hook for future deep integration.
        """
        core_targets = [Path(f).name for f in target_files if Path(f).name in self.CORE_CLUSTER_FILES]
        if not core_targets:
            return True

        self._record_cluster_event(
            "core_update_review",
            {"targets": core_targets, "simulation_success": simulation_success},
        )

        if not simulation_success:
            self._print("❌ Arbiter veto: simulation failed for core update.")
            self._record_cluster_event(
                "core_update_veto",
                {"reason": "simulation_failed", "targets": core_targets},
            )
            return False

        self._print("🧮 Arbiter C approves core update (simulation passed).")
        self._record_cluster_event(
            "core_update_approved",
            {"targets": core_targets},
        )
        return True

    # ------------------------------------------------------------------
    # Minimal cluster-health entry point for peers
    # ------------------------------------------------------------------

    def emit_cluster_health_payload(self) -> None:
        """
        Print a JSON payload describing this node's health.

        Used when this script is invoked with --cluster-health, so that A/B
        can probe C just like C probes them.

        Quiet mode must be enabled in the CLI for this path.
        """
        payload = {
            "status": "healthy",
            "capabilities": self._local_node_capabilities(),
            "note": "Dev-Nuclear arbiter node (C, hybrid/lean)",
        }
        self._record_cluster_event("cluster_health_emitted", {"payload": payload})
        # No prints, no banners: JSON ONLY.
        sys.stdout.write(json.dumps(payload))
        sys.stdout.flush()

    # ------------------------------------------------------------------
    # Interactive arbiter shell (no LLM, no patching)
    # ------------------------------------------------------------------

    def interactive_mode(self) -> None:
        """Small REPL focused on cluster introspection and elections."""
        self._print("\n⚖️  Dev-Nuclear ARBITER interactive mode (Node C)")
        self._print("Commands:")
        self._print("  status           - Show cluster status")
        self._print("  elect            - Auto-elect best primary and persist")
        self._print("  swap <node>      - Force primary swap to node (A/B/C)")
        self._print("  show-primary     - Show current primary")
        self._print("  quit             - Exit\n")

        while True:
            try:
                command = input("\nnuclear-dev[C]> ").strip()

                if command == "status":
                    self.print_cluster_status()

                elif command == "elect":
                    self.auto_elect_primary()

                elif command.startswith("swap "):
                    node = command.split(maxsplit=1)[-1]
                    self.safe_swap_primary(node)

                elif command == "show-primary":
                    self._print(f"Current primary: {self.cluster_state.primary}")

                elif command == "quit":
                    break

                elif command == "":
                    continue

                else:
                    self._print("Unknown command")

            except KeyboardInterrupt:
                self._print("\n^C – use 'quit' to exit.")
            except EOFError:
                self._print("\nEOF – exiting.")
                break


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dev-Nuclear Model-3 Cluster (Node C – hybrid arbiter)"
    )
    parser.add_argument(
        "--root",
        "-r",
        default=".",
        help="Project root directory",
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
    parser.add_argument(
        "--auto-elect",
        action="store_true",
        help="Run election and set the best primary, then exit",
    )

    args = parser.parse_args()

    # Fast path: cluster-health → quiet, JSON-only, minimal footprint.
    if args.cluster_health:
        agent = DevAgentNuclear(
            project_root=args.root,
            node_id="C",
            quiet=True,
        )
        agent.emit_cluster_health_payload()
        return

    # Normal arbiter mode
    agent = DevAgentNuclear(
        project_root=args.root,
        node_id="C",
        quiet=False,
    )

    if args.cluster_status:
        agent.print_cluster_status()
        return

    if args.cluster_swap:
        agent.safe_swap_primary(args.cluster_swap)
        return

    if args.auto_elect:
        agent.auto_elect_primary()
        return

    # Default: interactive REPL
    agent.interactive_mode()


if __name__ == "__main__":
    main()
