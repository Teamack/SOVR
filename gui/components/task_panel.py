"""
Task Execution Panel Component
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable


class TaskExecutionPanel(ttk.Frame):
    """Panel for task execution and output."""

    def __init__(self, parent, on_execute: Optional[Callable] = None, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_execute = on_execute
        self._build_ui()

    def _build_ui(self):
        """Build the task panel UI."""
        # Placeholder - full implementation in main_window.py
        ttk.Label(self, text="Task Execution Panel").pack()

    def get_task_text(self) -> str:
        """Get current task text."""
        return ""

    def append_output(self, text: str):
        """Append text to output."""
        pass

    def clear_output(self):
        """Clear output area."""
        pass
