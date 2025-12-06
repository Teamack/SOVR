"""
Agent Control Panel Component
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable, Dict, Any, List


class AgentControlPanel(ttk.Frame):
    """Panel for controlling SOVR agents."""

    def __init__(self, parent, on_action: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_action = on_action
        self.agent_cards: Dict[str, ttk.Frame] = {}
        self._build_ui()

    def _build_ui(self):
        """Build the agent panel UI."""
        # Placeholder - full implementation in main_window.py
        ttk.Label(self, text="Agent Control Panel").pack()

    def update_agent_status(self, agent_name: str, status: str):
        """Update agent status indicator."""
        pass

    def get_agent_actions(self, agent_name: str) -> List[str]:
        """Get available actions for an agent."""
        return []
