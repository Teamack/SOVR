#!/usr/bin/env python3
"""
dev_nuclear.py – SOVR Model-3 DevNuclearAgent v4.0
--------------------------------------------------

Role:
    • Mirror node implementation for Dev-Nuclear cluster (Nodes A and B)
    • Thin orchestration wrapper around:
        - MemoryGrid v3.0 (unified memory layer)
        - ForgeAgent v4.0 (patch generation + simulation + apply)

Design:
    • DevNuclearAgent does NOT talk to LLMs directly.
    • All semantic work is delegated to ForgeAgent.
    • All memory fusion is delegated to MemoryGrid.
    • This keeps the node small, patchable, and cluster-safe.

Expected usage (by dev_agent_coordinator.py):

    from dev_nuclear import DevNuclearAgent
    agent_a = DevNuclearAgent(project_root=".", node_id="A", grid=grid)
    result = agent_a.run_task("Fix Oracle crash", focus_files=None)

Return contract (for coordinator):

    {
        "success": bool,
        "patches": { "path.py": "new content", ... }  # may be empty if ForgeAgent applies internally
        "simulation": any or None,
        "node_id": "A" or "B",
        "strategy": "conservative" | "exploratory" | ...,
        "meta": { ... optional diagnostic info ... }
    }
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.forge_agent import ForgeAgent
from app.memory.memory_grid import MemoryGrid


# ======================================================================
# NODE STRATEGY CONFIG
# ======================================================================

@dataclass
class NodeStrategy:
    name: str
    description: str
    # room for tuning knobs later (e.g., temperature, refactorism, etc.)


NODE_STRATEGIES: Dict[str, NodeStrategy] = {
    "A": NodeStrategy(
        name="conservative",
        description=(
            "Prefer minimal, surgical changes. Preserve existing structure where possible. "
            "Prioritize safety, backwards compatibility, and small diffs."
        ),
    ),
    "B": NodeStrategy(
        name="exploratory",
        description=(
            "More willing to refactor, reorganize, and simplify. "
            "Accepts larger diffs if they clearly reduce complexity or risk long term."
        ),
    ),
}


# ======================================================================
# DEV NUCLEAR AGENT (MIRROR NODE)
# ======================================================================

class DevNuclearAgent:
    """
    Mirror node for Dev-Nuclear cluster (Nodes A and B).

    Responsibilities:
        • Shape the TASK according to node strategy (A vs B).
        • Ask MemoryGrid for agent context (hotspots, risk, decisions).
        • Delegate patch lifecycle to ForgeAgent v4.
        • Return a normalized result dict to the coordinator.

    It does NOT:
        • Talk to LLMs directly.
        • Apply patches manually.
        • Run simulations directly.
        • Bypass MemoryGrid or ProjectMemory.
    """

    def __init__(
        self,
        project_root: str = ".",
        node_id: str = "A",
        grid: Optional[MemoryGrid] = None,
        quiet: bool = True,
    ):
        self.root = Path(project_root).resolve()
        self.node_id = node_id.upper() if node_id else "A"
        self.quiet = quiet

        # MemoryGrid – unified memory surface (shared across nodes if passed)
        self.grid = grid or MemoryGrid(str(self.root), quiet=quiet)

        # ForgeAgent – handles context, LLM, patches, simulation, apply, memory logging
        # We pass shared analyzers from the grid for cluster mode performance
        self.forge = ForgeAgent(
            project_root=str(self.root),
            project_memory=self.grid.memory,
            quiet=quiet,
            # Share analyzers from grid to avoid duplicate initialization
            shared_indexer=self.grid.indexer,
            shared_oracle=self.grid.oracle,
            shared_temporal=self.grid.temporal,
            shared_impact=self.grid.impact,
        )

        # Strategy config
        self.strategy = NODE_STRATEGIES.get(
            self.node_id,
            NodeStrategy(
                name="default",
                description=(
                    "Default node behavior. Balanced between minimal patches and refactors."
                ),
            ),
        )

    # ==================================================================
    # PUBLIC API
    # ==================================================================

    def run_task(
        self,
        task: str,
        focus_files: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Execute a development task under this node's strategy.

        Args:
            task: Natural language description of requested change.
            focus_files: Optional list of file paths to prioritize.

        Returns:
            dict structured for DevAgentCoordinator._extract_node_result():
                {
                    "success": bool,
                    "patches": {path: content},   # may be empty
                    "simulation": any or None,    # placeholder; ForgeAgent v4 hides simulator
                    "node_id": "A" or "B",
                    "strategy": "...",
                    "meta": { ... }
                }
        """
        # 1) Build memory-based context (hotspots, risk, decisions, prefs)
        agent_ctx = self.grid.build_agent_context(
            task=task,
            focus_files=focus_files,
            hotspot_limit=10,
        )

        # 2) Shape task according to node strategy
        shaped_task = self._shape_task(task, agent_ctx)

        # 3) Delegate to ForgeAgent
        forge_result = self._run_forge(shaped_task)

        # 4) Normalize result for coordinator
        result = self._normalize_result(forge_result, shaped_task, agent_ctx)

        return result

    # ==================================================================
    # INTERNAL HELPERS
    # ==================================================================

    def _shape_task(self, task: str, agent_ctx) -> str:
        """
        Inject node identity + strategy into the task to differentiate
        Node A and Node B behaviors without breaking ForgeAgent v4.
        """
        prefix = f"[Node {self.node_id} – {self.strategy.name}]"
        desc = self.strategy.description

        # We keep the original task intact but give ForgeAgent a hint
        # about how this node intends to approach the problem.
        shaped = (
            f"{prefix} {task}\n\n"
            f"Node {self.node_id} strategy: {desc}\n"
            f"Global risk level: {agent_ctx.global_risk:.2f}\n"
        )

        return shaped

    def _run_forge(self, shaped_task: str) -> Dict[str, Any]:
        """
        Wrap ForgeAgent.run_task, guarding against crashes and
        normalizing return shapes.
        """
        try:
            result = self.forge.run_task(shaped_task)
            if not isinstance(result, dict):
                return {"success": False, "error": "ForgeAgent returned non-dict result", "raw": result}
            return result
        except Exception as e:
            return {"success": False, "error": f"ForgeAgent failure: {e!r}"}

    def _normalize_result(
        self,
        forge_result: Dict[str, Any],
        shaped_task: str,
        agent_ctx,
    ) -> Dict[str, Any]:
        """
        Ensure a consistent result format for the coordinator and arbiter.
        """
        success = bool(forge_result.get("success", False))

        # ForgeAgent v4 currently may not expose patches or simulation details.
        # We treat them as optional and default to empty/None.
        patches = forge_result.get("patches", {}) or {}
        simulation = forge_result.get("simulation")

        meta = {
            "original_task": shaped_task,
            "node_id": self.node_id,
            "strategy": self.strategy.name,
            "global_risk": agent_ctx.global_risk,
            "decisions": agent_ctx.key_decisions,
            "preferences": agent_ctx.preferences,
            "notes": agent_ctx.notes,
            "forge_meta": {
                k: v
                for k, v in forge_result.items()
                if k not in {"success", "patches", "simulation"}
            },
        }

        return {
            "success": success,
            "patches": patches,
            "simulation": simulation,
            "node_id": self.node_id,
            "strategy": self.strategy.name,
            "meta": meta,
        }


# ======================================================================
# CLI (optional manual run)
# ======================================================================

if __name__ == "__main__":
    import argparse
    import json

    parser = argparse.ArgumentParser(description="DevNuclearAgent v4.0 (mirror node)")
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
        "--node",
        type=str,
        default="A",
        help="Node ID (A or B).",
    )
    args = parser.parse_args()

    task_text = " ".join(args.task).strip()
    if not task_text:
        print("Please provide a task description.")
        raise SystemExit(1)

    agent = DevNuclearAgent(project_root=args.root, node_id=args.node, quiet=False)
    result = agent.run_task(task_text)

    print(json.dumps(result, indent=2, default=str))
