"""
Dashboard Panel Component
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable, Dict, Any


class DashboardPanel(ttk.Frame):
    """Dashboard panel with health metrics and status."""

    def __init__(self, parent, on_action: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_action = on_action
        self._build_ui()

    def _build_ui(self):
        """Build the dashboard UI."""
        # Placeholder - full implementation in main_window.py
        ttk.Label(self, text="Dashboard Panel").pack()

    def update_metrics(self, metrics: Dict[str, Any]):
        """Update dashboard metrics."""
        pass

    def update_health_score(self, score: int):
        """Update health score display."""
        pass
