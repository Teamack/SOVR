"""
SOVR GUI Package
================

Modern GUI interface for SOVR development agent system.
"""

from gui.main_window import SOVRApplication
from gui.components.dashboard import DashboardPanel
from gui.components.agent_panel import AgentControlPanel
from gui.components.task_panel import TaskExecutionPanel

__all__ = [
    "SOVRApplication",
    "DashboardPanel",
    "AgentControlPanel",
    "TaskExecutionPanel",
]
