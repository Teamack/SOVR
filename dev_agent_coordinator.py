#!/usr/bin/env python3
"""
dev_agent_coordinator.py – SOVR Model-3 Dev Agent Coordinator v4.0
------------------------------------------------------------------

Role:
    • High-level orchestrator for SOVR's development agents.
    • Provides a clean entrypoint for:
        - Single-node patching (ForgeAgent-driven)
        - Cluster patching (A/B mirrors + C arbiter) – future-ready
    • Fuses MemoryGrid intelligence into the patch lifecycle.
    • NEVER calls LLMs directly – all LLM work is delegated to ForgeAgent.

Design guarantees:
    ✓ Root-scoped to a specific project_root
    ✓ Uses MemoryGrid for hotspots / risk / decisions / preferences
    ✓ Uses ForgeAgent v4 for patch generation + simulation
    ✓ Quiet-mode safe (no prints when quiet=True)
    ✓ Cluster logic degrades safely to single-node if nodes are unavailable
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any

from app.forge_agent import ForgeAgent
from app.memory.memory_grid import MemoryGrid
from app.patch_parser import PatchSet


# ======================================================================
# CLUSTER RESULT TYPES
# ======================================================================

@dataclass
class NodeResult:
    node_id: str
    success: bool
    patch_files: Dict[str, str]
    simulation: Optional[Any]
    raw: Dict[str, Any]


@dataclass
class CoordinationResult:
    mode: str  # "single" or "cluster"
    success: bool
    strategy: str
    final_patches: Dict[str, str]
    node_results: List[NodeResult]
    metadata: Dict[str, Any]


# ======================================================================
# DEV AGENT COORDINATOR V4
# ======================================================================

class DevAgentCoordinator:
    """
    Top-level orchestration layer for SOVR dev agents.

    Typical usage:

        coord = DevAgentCoordinator(project_root=".")
        res = coord.run_task("Refactor ForgeAgent error handling")

    In cluster mode (future-ready):

        res = coord.run_task("Fix Oracle crash", cluster=True)

    Cluster behavior:
        - Node A and Node B produce independent patch proposals
        - Node C (arbiter) decides which patch set to apply
        - If cluster wiring is missing or fails, we gracefully fall back
          to single-node ForgeAgent execution.
    """

    def __init__(self, project_root: str = ".", quiet: bool = True):
        self.root = Path(project_root).resolve()
        self.quiet = quiet

        # Unified memory surface
        self.grid = MemoryGrid(str(self.root), quiet=quiet)

        # Single-node Forge Agent
        self.forge = ForgeAgent(project_root=str(self.root), project_memory=self.grid.memory, quiet=quiet)

    # ==================================================================
    # HEALTH CHECK
    # ==================================================================

    def health_check(self) -> Dict[str, bool]:
        """Check all component health for diagnostics."""
        return {
            "memory_grid": self.grid is not None,
            "oracle": self.grid.oracle is not None if self.grid else False,
            "temporal": self.grid.temporal is not None if self.grid else False,
            "indexer": self.grid.indexer is not None if self.grid else False,
            "impact": self.grid.impact is not None if self.grid else False,
            "forge": self.forge is not None,
        }

    # ==================================================================
    # PUBLIC ENTRYPOINT
    # ==================================================================

    def run_task(
        self,
        task: str,
        focus_files: Optional[List[str]] = None,
        cluster: bool = False,
    ) -> CoordinationResult:
        """
        Main coordinator API.

        Args:
            task: Natural language description of the change.
            focus_files: Optional list of file paths to prioritize.
            cluster: If True, attempt A/B/C cluster orchestration, otherwise
                     use single-node ForgeAgent.

        Returns:
            CoordinationResult with full details.
        """
        if cluster:
            try:
                return self._run_cluster_task(task, focus_files)
            except Exception:
                # Any cluster failure falls back to single-node
                return self._run_single_node_task(task, focus_files)

        return self._run_single_node_task(task, focus_files)

    # ==================================================================
    # SINGLE-NODE MODE (ForgeAgent-only)
    # ==================================================================

    def _run_single_node_task(
        self,
        task: str,
        focus_files: Optional[List[str]] = None,
    ) -> CoordinationResult:
        # Pull memory-based context (hotspots, decisions, prefs, risk)
        ctx = self.grid.build_agent_context(task=task, focus_files=focus_files)

        # Let ForgeAgent handle patch generation + simulation
        forge_result = self.forge.run_task(task)

        patch_files: Dict[str, str] = forge_result.get("patches", {}) if isinstance(forge_result, dict) else {}
        success = bool(forge_result.get("success")) if isinstance(forge_result, dict) else False

        # Warn if patches are empty but operation was marked successful
        if not patch_files and success:
            if not self.quiet:
                print("[WARN] Task succeeded but no patches were returned - check ForgeAgent")
            patch_files = {}

        # Log to grid / memory (best-effort)
        self.grid.log_patch_outcome(
            task=task,
            patch_files=patch_files,
            success=success,
            simulation_result=None,  # ForgeAgent already wrapped simulator internally
        )

        node_result = NodeResult(
            node_id="FORGE_SINGLE",
            success=success,
            patch_files=patch_files,
            simulation=None,
            raw=forge_result if isinstance(forge_result, dict) else {"result": forge_result},
        )

        meta = {
            "global_risk": ctx.global_risk,
            "decisions": ctx.key_decisions,
            "preferences": ctx.preferences,
            "notes": ctx.notes,
        }

        return CoordinationResult(
            mode="single",
            success=success,
            strategy="forge_single_node",
            final_patches=patch_files,
            node_results=[node_result],
            metadata=meta,
        )

    # ==================================================================
    # CLUSTER MODE (A/B mirrors + C arbiter) – FUTURE-READY
    # ==================================================================

    def _run_cluster_task(
        self,
        task: str,
        focus_files: Optional[List[str]] = None,
    ) -> CoordinationResult:
        """
        Cluster orchestration.

        EXPECTED (once dev_nuclear.py and nuclear_dev.py are rebuilt):
            - dev_nuclear.DevNuclearAgent
            - nuclear_dev.NuclearDevArbiter

        Each mirror node implements:
            run_task(task: str, focus_files: Optional[List[str]], grid: MemoryGrid) -> dict

        Arbiter implements:
            adjudicate(task: str, results: List[NodeResult], grid: MemoryGrid) -> dict

        For now, if imports fail or interfaces don't match, we gracefully
        fall back to single-node mode.
        """
        ctx = self.grid.build_agent_context(task=task, focus_files=focus_files)

        try:
            from dev_nuclear import DevNuclearAgent  # type: ignore
            from nuclear_dev import NuclearDevArbiter  # type: ignore
        except Exception:
            # No cluster nodes available; degrade
            return self._run_single_node_task(task, focus_files)

        # Initialize nodes with shared grid
        node_a = DevNuclearAgent(project_root=str(self.root), node_id="A", grid=self.grid, quiet=self.quiet)
        node_b = DevNuclearAgent(project_root=str(self.root), node_id="B", grid=self.grid, quiet=self.quiet)
        arbiter = NuclearDevArbiter(project_root=str(self.root), grid=self.grid, quiet=self.quiet)

        # Mirrors produce proposals
        raw_a = node_a.run_task(task=task, focus_files=focus_files)
        raw_b = node_b.run_task(task=task, focus_files=focus_files)

        result_a = self._extract_node_result("A", raw_a)
        result_b = self._extract_node_result("B", raw_b)

        node_results = [result_a, result_b]

        # Arbiter decides final
        final = arbiter.adjudicate(
            task=task,
            node_results=node_results,
            agent_context=ctx,
        )

        final_patches: Dict[str, str] = final.get("patches", {})
        success = bool(final.get("success"))

        # Log outcome into MemoryGrid / ProjectMemory
        self.grid.log_patch_outcome(
            task=task,
            patch_files=final_patches,
            success=success,
            simulation_result=final.get("simulation"),
        )

        # Add Arbiter as a NodeResult for full cluster trace
        node_results.append(
            NodeResult(
                node_id="C_ARB",
                success=success,
                patch_files=final_patches,
                simulation=final.get("simulation"),
                raw=final,
            )
        )

        meta = {
            "strategy": final.get("strategy", "arbiter_quorum"),
            "global_risk": ctx.global_risk,
            "decisions": ctx.key_decisions,
            "preferences": ctx.preferences,
            "notes": ctx.notes,
        }

        return CoordinationResult(
            mode="cluster",
            success=success,
            strategy=meta["strategy"],
            final_patches=final_patches,
            node_results=node_results,
            metadata=meta,
        )

    # ==================================================================
    # INTERNAL HELPERS
    # ==================================================================

    def _extract_node_result(self, node_id: str, raw: Dict[str, Any]) -> NodeResult:
        """
        Normalize node output into NodeResult.

        Expected structure from node.run_task():
            {
                "success": bool,
                "patches": {path: content},
                "simulation": SimulationResult or dict,
                ...
            }
        """
        patches = raw.get("patches", {}) if isinstance(raw, dict) else {}
        success = bool(raw.get("success")) if isinstance(raw, dict) else False
        sim = raw.get("simulation") if isinstance(raw, dict) else None

        return NodeResult(
            node_id=node_id,
            success=success,
            patch_files=patches,
            simulation=sim,
            raw=raw if isinstance(raw, dict) else {"result": raw},
        )


# ======================================================================
# CLI ENTRYPOINT
# ======================================================================

def _print_json(data: Any):
    print(json.dumps(data, indent=2, default=str))


def main():
    import argparse
    from app.startup_themes import show_startup

    parser = argparse.ArgumentParser(description="SOVR Dev Agent Coordinator v4.0")
    parser.add_argument(
        "task",
        nargs="*",
        help="Natural language description of the change to make.",
    )
    parser.add_argument(
        "--root",
        type=str,
        default=".",
        help="Project root directory (default: current directory).",
    )
    parser.add_argument(
        "--cluster",
        action="store_true",
        help="Attempt to run in cluster mode (A/B/C). Falls back to single-node on failure.",
    )
    parser.add_argument(
        "--theme",
        type=str,
        choices=["cyber", "minimal", "retro", "hacker", "neon", "random"],
        default="cyber",
        help="Startup theme (default: cyber)",
    )
    parser.add_argument(
        "--no-banner",
        action="store_true",
        help="Skip the startup banner",
    )
    args = parser.parse_args()

    task_text = " ".join(args.task).strip()
    if not task_text:
        print("Please provide a task description.")
        raise SystemExit(1)

    # Show awesome startup banner
    if not args.no_banner:
        show_startup(
            theme=args.theme,
            project_root=Path(args.root).resolve(),
            show_tips=False
        )

    coord = DevAgentCoordinator(project_root=args.root, quiet=False)
    result = coord.run_task(task_text, cluster=args.cluster)

    _print_json({
        "mode": result.mode,
        "success": result.success,
        "strategy": result.strategy,
        "final_patches": result.final_patches,
        "metadata": result.metadata,
        "node_results": [
            {
                "node_id": nr.node_id,
                "success": nr.success,
                "patch_files": list(nr.patch_files.keys()),
            }
            for nr in result.node_results
        ],
    })


if __name__ == "__main__":
    main()
