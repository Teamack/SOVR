#!/usr/bin/env python3
"""
SOVR Main GUI Application
=========================

Full-featured GUI for the SOVR AI development agent system.

Features:
- Project selector and management
- Real-time health dashboard with self-audit
- Agent control panel (Forge, Oracle, Temporal, Impact)
- Task execution interface
- Debate orchestration
- Memory/context viewer
- Self-healing recommendations
- Real-time logging
"""

import sys
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================================
# THEME AND STYLING
# ============================================================================

class SOVRTheme:
    """Modern dark theme for SOVR GUI."""

    # Colors
    BG_DARK = "#1a1a2e"
    BG_MEDIUM = "#16213e"
    BG_LIGHT = "#0f3460"
    BG_CARD = "#1f2937"

    ACCENT_PRIMARY = "#e94560"
    ACCENT_SECONDARY = "#00d9ff"
    ACCENT_SUCCESS = "#10b981"
    ACCENT_WARNING = "#f59e0b"
    ACCENT_ERROR = "#ef4444"

    TEXT_PRIMARY = "#f8fafc"
    TEXT_SECONDARY = "#94a3b8"
    TEXT_MUTED = "#64748b"

    # Fonts
    FONT_FAMILY = "Segoe UI"
    FONT_SIZE_LARGE = 14
    FONT_SIZE_NORMAL = 11
    FONT_SIZE_SMALL = 9

    @classmethod
    def apply(cls, root: tk.Tk):
        """Apply theme to root window."""
        style = ttk.Style()

        # Try to use clam theme as base (most customizable)
        try:
            style.theme_use("clam")
        except:
            pass

        # Configure colors
        style.configure(".",
            background=cls.BG_DARK,
            foreground=cls.TEXT_PRIMARY,
            font=(cls.FONT_FAMILY, cls.FONT_SIZE_NORMAL),
        )

        # Frame styles
        style.configure("TFrame", background=cls.BG_DARK)
        style.configure("Card.TFrame", background=cls.BG_CARD)
        style.configure("Dark.TFrame", background=cls.BG_MEDIUM)

        # Label styles
        style.configure("TLabel",
            background=cls.BG_DARK,
            foreground=cls.TEXT_PRIMARY,
        )
        style.configure("Title.TLabel",
            font=(cls.FONT_FAMILY, 18, "bold"),
            foreground=cls.ACCENT_SECONDARY,
        )
        style.configure("Subtitle.TLabel",
            font=(cls.FONT_FAMILY, 12),
            foreground=cls.TEXT_SECONDARY,
        )
        style.configure("Status.TLabel",
            font=(cls.FONT_FAMILY, cls.FONT_SIZE_SMALL),
        )
        style.configure("Success.TLabel", foreground=cls.ACCENT_SUCCESS)
        style.configure("Warning.TLabel", foreground=cls.ACCENT_WARNING)
        style.configure("Error.TLabel", foreground=cls.ACCENT_ERROR)

        # Button styles
        style.configure("TButton",
            background=cls.BG_LIGHT,
            foreground=cls.TEXT_PRIMARY,
            padding=(15, 8),
            font=(cls.FONT_FAMILY, cls.FONT_SIZE_NORMAL),
        )
        style.map("TButton",
            background=[("active", cls.ACCENT_PRIMARY)],
        )

        style.configure("Accent.TButton",
            background=cls.ACCENT_PRIMARY,
        )
        style.configure("Success.TButton",
            background=cls.ACCENT_SUCCESS,
        )

        # Entry styles
        style.configure("TEntry",
            fieldbackground=cls.BG_MEDIUM,
            foreground=cls.TEXT_PRIMARY,
            insertcolor=cls.TEXT_PRIMARY,
            padding=8,
        )

        # Notebook (tabs)
        style.configure("TNotebook",
            background=cls.BG_DARK,
            tabmargins=[2, 5, 2, 0],
        )
        style.configure("TNotebook.Tab",
            background=cls.BG_MEDIUM,
            foreground=cls.TEXT_SECONDARY,
            padding=[15, 8],
            font=(cls.FONT_FAMILY, cls.FONT_SIZE_NORMAL),
        )
        style.map("TNotebook.Tab",
            background=[("selected", cls.BG_LIGHT)],
            foreground=[("selected", cls.TEXT_PRIMARY)],
        )

        # Progressbar
        style.configure("TProgressbar",
            background=cls.ACCENT_SUCCESS,
            troughcolor=cls.BG_MEDIUM,
            thickness=8,
        )
        style.configure("Warning.Horizontal.TProgressbar",
            background=cls.ACCENT_WARNING,
        )
        style.configure("Error.Horizontal.TProgressbar",
            background=cls.ACCENT_ERROR,
        )

        # Treeview
        style.configure("Treeview",
            background=cls.BG_MEDIUM,
            foreground=cls.TEXT_PRIMARY,
            fieldbackground=cls.BG_MEDIUM,
            rowheight=28,
        )
        style.configure("Treeview.Heading",
            background=cls.BG_LIGHT,
            foreground=cls.TEXT_PRIMARY,
            font=(cls.FONT_FAMILY, cls.FONT_SIZE_NORMAL, "bold"),
        )
        style.map("Treeview",
            background=[("selected", cls.BG_LIGHT)],
        )

        # LabelFrame
        style.configure("TLabelframe",
            background=cls.BG_DARK,
        )
        style.configure("TLabelframe.Label",
            background=cls.BG_DARK,
            foreground=cls.ACCENT_SECONDARY,
            font=(cls.FONT_FAMILY, cls.FONT_SIZE_NORMAL, "bold"),
        )


# ============================================================================
# MESSAGE QUEUE FOR THREAD-SAFE GUI UPDATES
# ============================================================================

@dataclass
class GUIMessage:
    """Thread-safe message for GUI updates."""
    msg_type: str
    component: str
    data: Any
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class MessageBus:
    """Thread-safe message bus for GUI updates."""

    def __init__(self):
        self.queue = queue.Queue()
        self.subscribers: Dict[str, List[Callable]] = {}

    def publish(self, msg_type: str, component: str, data: Any):
        """Publish message to queue."""
        msg = GUIMessage(msg_type=msg_type, component=component, data=data)
        self.queue.put(msg)

    def subscribe(self, msg_type: str, callback: Callable):
        """Subscribe to message type."""
        if msg_type not in self.subscribers:
            self.subscribers[msg_type] = []
        self.subscribers[msg_type].append(callback)

    def process_pending(self, root: tk.Tk):
        """Process pending messages (call from main thread)."""
        try:
            while True:
                msg = self.queue.get_nowait()
                handlers = self.subscribers.get(msg.msg_type, [])
                handlers.extend(self.subscribers.get("*", []))  # Wildcard handlers
                for handler in handlers:
                    try:
                        handler(msg)
                    except Exception as e:
                        print(f"Handler error: {e}")
        except queue.Empty:
            pass

        # Schedule next check
        root.after(100, lambda: self.process_pending(root))


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class SOVRApplication:
    """Main SOVR GUI Application."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("SOVR - Self-Optimizing Versioning Repository")
        self.root.geometry("1400x900")
        self.root.minsize(1200, 700)

        # Set icon if available
        try:
            icon_path = PROJECT_ROOT / "assets" / "icon.ico"
            if icon_path.exists():
                self.root.iconbitmap(str(icon_path))
        except:
            pass

        # Configure dark background
        self.root.configure(bg=SOVRTheme.BG_DARK)

        # Apply theme
        SOVRTheme.apply(self.root)

        # Message bus for thread-safe updates
        self.message_bus = MessageBus()

        # Project state
        self.project_root: Optional[Path] = None
        self.agents: Dict[str, Any] = {}
        self.is_auditing = False

        # Build UI
        self._build_ui()

        # Start message processing
        self.message_bus.process_pending(self.root)

        # Auto-audit on startup
        self.root.after(500, self._run_self_audit)

    def _build_ui(self):
        """Build the main UI layout."""
        # Main container
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Header
        self._build_header()

        # Content area with notebook
        self._build_content()

        # Status bar
        self._build_status_bar()

    def _build_header(self):
        """Build header with project selector."""
        header = ttk.Frame(self.main_frame)
        header.pack(fill=tk.X, pady=(0, 10))

        # Logo/Title
        title_frame = ttk.Frame(header)
        title_frame.pack(side=tk.LEFT)

        ttk.Label(
            title_frame,
            text="SOVR",
            style="Title.TLabel",
        ).pack(side=tk.LEFT)

        ttk.Label(
            title_frame,
            text="  v0.1.0 - AI Development Agent",
            style="Subtitle.TLabel",
        ).pack(side=tk.LEFT, padx=(10, 0))

        # Project selector
        project_frame = ttk.Frame(header)
        project_frame.pack(side=tk.RIGHT)

        ttk.Label(
            project_frame,
            text="Project:",
            style="Subtitle.TLabel",
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.project_var = tk.StringVar(value="No project selected")
        self.project_entry = ttk.Entry(
            project_frame,
            textvariable=self.project_var,
            width=50,
            state="readonly",
        )
        self.project_entry.pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(
            project_frame,
            text="Browse",
            command=self._browse_project,
        ).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(
            project_frame,
            text="Use Current",
            command=self._use_current_project,
        ).pack(side=tk.LEFT)

    def _build_content(self):
        """Build main content area with tabs."""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Dashboard tab
        self.dashboard_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.dashboard_frame, text="  Dashboard  ")
        self._build_dashboard()

        # Task Execution tab
        self.task_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.task_frame, text="  Task Execution  ")
        self._build_task_panel()

        # Agents tab
        self.agents_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.agents_frame, text="  Agents  ")
        self._build_agents_panel()

        # Debate tab
        self.debate_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.debate_frame, text="  Debate  ")
        self._build_debate_panel()

        # Memory tab
        self.memory_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.memory_frame, text="  Memory  ")
        self._build_memory_panel()

        # Logs tab
        self.logs_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.logs_frame, text="  Logs  ")
        self._build_logs_panel()

    def _build_dashboard(self):
        """Build dashboard with health metrics."""
        # Top row - health cards
        cards_frame = ttk.Frame(self.dashboard_frame)
        cards_frame.pack(fill=tk.X, pady=10)

        # Health Score Card
        self.health_card = self._create_metric_card(
            cards_frame, "System Health", "---", "Auditing..."
        )
        self.health_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        # Files Indexed Card
        self.files_card = self._create_metric_card(
            cards_frame, "Files Indexed", "0", "Python files"
        )
        self.files_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Issues Card
        self.issues_card = self._create_metric_card(
            cards_frame, "Issues Found", "0", "Total issues"
        )
        self.issues_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Memory Events Card
        self.memory_card = self._create_metric_card(
            cards_frame, "Memory Events", "0", "Logged events"
        )
        self.memory_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Middle row - issues and recommendations
        middle_frame = ttk.Frame(self.dashboard_frame)
        middle_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        # Issues list
        issues_container = ttk.LabelFrame(middle_frame, text="Critical Issues")
        issues_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        self.issues_tree = ttk.Treeview(
            issues_container,
            columns=("severity", "file", "description"),
            show="headings",
            height=10,
        )
        self.issues_tree.heading("severity", text="Severity")
        self.issues_tree.heading("file", text="File")
        self.issues_tree.heading("description", text="Description")
        self.issues_tree.column("severity", width=80)
        self.issues_tree.column("file", width=200)
        self.issues_tree.column("description", width=400)

        issues_scroll = ttk.Scrollbar(issues_container, orient=tk.VERTICAL, command=self.issues_tree.yview)
        self.issues_tree.configure(yscrollcommand=issues_scroll.set)

        self.issues_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        issues_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Recommendations
        rec_container = ttk.LabelFrame(middle_frame, text="Self-Healing Recommendations")
        rec_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        self.recommendations_text = tk.Text(
            rec_container,
            wrap=tk.WORD,
            height=10,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=(SOVRTheme.FONT_FAMILY, SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )
        self.recommendations_text.pack(fill=tk.BOTH, expand=True)
        self.recommendations_text.insert("1.0", "Running self-audit...")
        self.recommendations_text.config(state=tk.DISABLED)

        # Bottom row - action buttons
        actions_frame = ttk.Frame(self.dashboard_frame)
        actions_frame.pack(fill=tk.X, pady=10)

        ttk.Button(
            actions_frame,
            text="Run Full Audit",
            command=self._run_self_audit,
            style="Accent.TButton",
        ).pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(
            actions_frame,
            text="Auto-Fix Issues",
            command=self._auto_fix_issues,
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            actions_frame,
            text="Refresh Metrics",
            command=self._refresh_metrics,
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            actions_frame,
            text="Export Report",
            command=self._export_report,
        ).pack(side=tk.LEFT, padx=5)

    def _create_metric_card(self, parent, title: str, value: str, subtitle: str) -> ttk.Frame:
        """Create a metric display card."""
        card = ttk.Frame(parent, style="Card.TFrame")
        card.configure(padding=15)

        # Configure grid weights
        card.columnconfigure(0, weight=1)

        ttk.Label(
            card,
            text=title,
            style="Subtitle.TLabel",
        ).grid(row=0, column=0, sticky="w")

        value_label = ttk.Label(
            card,
            text=value,
            font=(SOVRTheme.FONT_FAMILY, 28, "bold"),
            foreground=SOVRTheme.ACCENT_SECONDARY,
        )
        value_label.grid(row=1, column=0, sticky="w", pady=5)

        sub_label = ttk.Label(
            card,
            text=subtitle,
            style="Status.TLabel",
            foreground=SOVRTheme.TEXT_MUTED,
        )
        sub_label.grid(row=2, column=0, sticky="w")

        # Store references
        card.value_label = value_label
        card.sub_label = sub_label

        return card

    def _build_task_panel(self):
        """Build task execution panel."""
        # Task input section
        input_frame = ttk.LabelFrame(self.task_frame, text="Task Description")
        input_frame.pack(fill=tk.X, pady=10, padx=10)

        self.task_input = tk.Text(
            input_frame,
            height=4,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=(SOVRTheme.FONT_FAMILY, SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
            insertbackground=SOVRTheme.TEXT_PRIMARY,
        )
        self.task_input.pack(fill=tk.X, padx=5, pady=5)
        self.task_input.insert("1.0", "Describe the development task you want to execute...")
        self.task_input.bind("<FocusIn>", self._clear_task_placeholder)

        # Options section
        options_frame = ttk.Frame(self.task_frame)
        options_frame.pack(fill=tk.X, pady=5, padx=10)

        # Mode selection
        ttk.Label(options_frame, text="Mode:").pack(side=tk.LEFT, padx=(0, 5))

        self.mode_var = tk.StringVar(value="single")
        ttk.Radiobutton(
            options_frame,
            text="Single Node",
            variable=self.mode_var,
            value="single",
        ).pack(side=tk.LEFT, padx=5)

        ttk.Radiobutton(
            options_frame,
            text="Cluster (A/B/C)",
            variable=self.mode_var,
            value="cluster",
        ).pack(side=tk.LEFT, padx=5)

        # Simulate only option
        self.simulate_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            options_frame,
            text="Simulate before applying",
            variable=self.simulate_var,
        ).pack(side=tk.LEFT, padx=20)

        # Execute button
        ttk.Button(
            options_frame,
            text="Execute Task",
            command=self._execute_task,
            style="Accent.TButton",
        ).pack(side=tk.RIGHT)

        # Output section
        output_frame = ttk.LabelFrame(self.task_frame, text="Execution Output")
        output_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=10)

        self.task_output = tk.Text(
            output_frame,
            wrap=tk.WORD,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=("Consolas", SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )

        output_scroll = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.task_output.yview)
        self.task_output.configure(yscrollcommand=output_scroll.set)

        self.task_output.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        output_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.task_output.insert("1.0", "Ready for task execution...\n")
        self.task_output.config(state=tk.DISABLED)

    def _build_agents_panel(self):
        """Build agents control panel."""
        # Create grid of agent cards
        agents_grid = ttk.Frame(self.agents_frame)
        agents_grid.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Configure grid
        for i in range(2):
            agents_grid.columnconfigure(i, weight=1)
        for i in range(3):
            agents_grid.rowconfigure(i, weight=1)

        # ForgeAgent card
        self.forge_card = self._create_agent_card(
            agents_grid,
            "ForgeAgent",
            "Patch generation and application engine",
            ["Generate Patches", "Apply Patches", "Rollback"],
            row=0, col=0,
        )

        # OracleAnalyzer card
        self.oracle_card = self._create_agent_card(
            agents_grid,
            "OracleAnalyzer",
            "Static analysis and health monitoring",
            ["Run Analysis", "Security Scan", "View Report"],
            row=0, col=1,
        )

        # TemporalIntelligence card
        self.temporal_card = self._create_agent_card(
            agents_grid,
            "TemporalIntelligence",
            "Git history and bug prediction",
            ["Analyze History", "Predict Bugs", "Export Timeline"],
            row=1, col=0,
        )

        # ImpactAnalyzer card
        self.impact_card = self._create_agent_card(
            agents_grid,
            "ImpactAnalyzer",
            "Change impact and risk assessment",
            ["Calculate Risk", "Analyze Files", "View Dependencies"],
            row=1, col=1,
        )

        # MemoryGrid card
        self.memgrid_card = self._create_agent_card(
            agents_grid,
            "MemoryGrid",
            "Unified memory and context surface",
            ["View Hotspots", "Build Context", "View Profiles"],
            row=2, col=0,
        )

        # CodebaseIndexer card
        self.indexer_card = self._create_agent_card(
            agents_grid,
            "CodebaseIndexer",
            "Semantic code indexing",
            ["Reindex", "Search Files", "Export Index"],
            row=2, col=1,
        )

    def _create_agent_card(self, parent, name: str, description: str,
                           actions: List[str], row: int, col: int) -> ttk.Frame:
        """Create an agent control card."""
        card = ttk.LabelFrame(parent, text=name)
        card.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)

        # Status indicator
        status_frame = ttk.Frame(card)
        status_frame.pack(fill=tk.X, padx=10, pady=5)

        status_indicator = tk.Canvas(
            status_frame,
            width=12,
            height=12,
            bg=SOVRTheme.BG_DARK,
            highlightthickness=0,
        )
        status_indicator.create_oval(2, 2, 10, 10, fill=SOVRTheme.TEXT_MUTED, outline="")
        status_indicator.pack(side=tk.LEFT)

        ttk.Label(
            status_frame,
            text="Not initialized",
            style="Status.TLabel",
        ).pack(side=tk.LEFT, padx=5)

        # Description
        ttk.Label(
            card,
            text=description,
            style="Subtitle.TLabel",
            wraplength=250,
        ).pack(padx=10, pady=5)

        # Action buttons
        actions_frame = ttk.Frame(card)
        actions_frame.pack(fill=tk.X, padx=10, pady=10)

        for action in actions:
            btn = ttk.Button(
                actions_frame,
                text=action,
                command=lambda a=action, n=name: self._agent_action(n, a),
            )
            btn.pack(side=tk.LEFT, padx=(0, 5))

        # Store references
        card.status_indicator = status_indicator
        card.status_label = status_frame.winfo_children()[1]

        return card

    def _build_debate_panel(self):
        """Build debate orchestration panel."""
        # Issue input
        issue_frame = ttk.LabelFrame(self.debate_frame, text="Issue for Debate")
        issue_frame.pack(fill=tk.X, pady=10, padx=10)

        self.debate_issue = tk.Text(
            issue_frame,
            height=3,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=(SOVRTheme.FONT_FAMILY, SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
            insertbackground=SOVRTheme.TEXT_PRIMARY,
        )
        self.debate_issue.pack(fill=tk.X, padx=5, pady=5)

        # Persona selection
        personas_frame = ttk.LabelFrame(self.debate_frame, text="Personas")
        personas_frame.pack(fill=tk.X, pady=5, padx=10)

        self.persona_vars = {}
        personas = [
            ("Architect", True),
            ("SafetyOfficer", True),
            ("PerformanceEngineer", True),
            ("Minimalist", True),
            ("Innovator", True),
        ]

        for persona, default in personas:
            var = tk.BooleanVar(value=default)
            self.persona_vars[persona] = var
            ttk.Checkbutton(
                personas_frame,
                text=persona,
                variable=var,
            ).pack(side=tk.LEFT, padx=10, pady=5)

        # Debate options
        options_frame = ttk.Frame(self.debate_frame)
        options_frame.pack(fill=tk.X, pady=5, padx=10)

        ttk.Label(options_frame, text="Max Rounds:").pack(side=tk.LEFT, padx=(0, 5))
        self.rounds_var = tk.StringVar(value="3")
        rounds_spin = ttk.Spinbox(
            options_frame,
            from_=1,
            to=10,
            width=5,
            textvariable=self.rounds_var,
        )
        rounds_spin.pack(side=tk.LEFT, padx=(0, 20))

        ttk.Button(
            options_frame,
            text="Start Debate",
            command=self._start_debate,
            style="Accent.TButton",
        ).pack(side=tk.RIGHT)

        # Debate transcript
        transcript_frame = ttk.LabelFrame(self.debate_frame, text="Debate Transcript")
        transcript_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=10)

        self.debate_transcript = tk.Text(
            transcript_frame,
            wrap=tk.WORD,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=(SOVRTheme.FONT_FAMILY, SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )

        transcript_scroll = ttk.Scrollbar(
            transcript_frame, orient=tk.VERTICAL, command=self.debate_transcript.yview
        )
        self.debate_transcript.configure(yscrollcommand=transcript_scroll.set)

        self.debate_transcript.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        transcript_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.debate_transcript.insert("1.0", "Configure and start a debate above...\n")
        self.debate_transcript.config(state=tk.DISABLED)

    def _build_memory_panel(self):
        """Build memory viewer panel."""
        # Stats section
        stats_frame = ttk.Frame(self.memory_frame)
        stats_frame.pack(fill=tk.X, pady=10, padx=10)

        # Memory stats
        self.memory_stats_label = ttk.Label(
            stats_frame,
            text="Memory Statistics: Loading...",
            style="Subtitle.TLabel",
        )
        self.memory_stats_label.pack(side=tk.LEFT)

        ttk.Button(
            stats_frame,
            text="Refresh",
            command=self._refresh_memory,
        ).pack(side=tk.RIGHT)

        # Content area
        content_frame = ttk.Frame(self.memory_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=10)

        # Left - Categories
        categories_frame = ttk.LabelFrame(content_frame, text="Categories")
        categories_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))

        self.memory_categories = tk.Listbox(
            categories_frame,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            selectbackground=SOVRTheme.ACCENT_PRIMARY,
            font=(SOVRTheme.FONT_FAMILY, SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            width=25,
            height=20,
        )
        self.memory_categories.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        categories = ["Patterns", "Decisions", "Corrections", "Events", "Episodes", "Hotspots"]
        for cat in categories:
            self.memory_categories.insert(tk.END, cat)

        self.memory_categories.bind("<<ListboxSelect>>", self._on_memory_category_select)

        # Right - Content viewer
        viewer_frame = ttk.LabelFrame(content_frame, text="Content")
        viewer_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.memory_content = tk.Text(
            viewer_frame,
            wrap=tk.WORD,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=("Consolas", SOVRTheme.FONT_SIZE_NORMAL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )

        content_scroll = ttk.Scrollbar(
            viewer_frame, orient=tk.VERTICAL, command=self.memory_content.yview
        )
        self.memory_content.configure(yscrollcommand=content_scroll.set)

        self.memory_content.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        content_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.memory_content.insert("1.0", "Select a category to view content...")
        self.memory_content.config(state=tk.DISABLED)

    def _build_logs_panel(self):
        """Build logs viewer panel."""
        # Controls
        controls_frame = ttk.Frame(self.logs_frame)
        controls_frame.pack(fill=tk.X, pady=10, padx=10)

        ttk.Label(controls_frame, text="Filter:").pack(side=tk.LEFT, padx=(0, 5))

        self.log_filter_var = tk.StringVar(value="all")
        for level in ["all", "info", "warning", "error"]:
            ttk.Radiobutton(
                controls_frame,
                text=level.title(),
                variable=self.log_filter_var,
                value=level,
            ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            controls_frame,
            text="Clear Logs",
            command=self._clear_logs,
        ).pack(side=tk.RIGHT)

        ttk.Button(
            controls_frame,
            text="Export Logs",
            command=self._export_logs,
        ).pack(side=tk.RIGHT, padx=5)

        # Log viewer
        log_frame = ttk.Frame(self.logs_frame)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.log_text = tk.Text(
            log_frame,
            wrap=tk.WORD,
            bg=SOVRTheme.BG_MEDIUM,
            fg=SOVRTheme.TEXT_PRIMARY,
            font=("Consolas", SOVRTheme.FONT_SIZE_SMALL),
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )

        log_scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)

        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Configure tags for log levels
        self.log_text.tag_configure("info", foreground=SOVRTheme.ACCENT_SECONDARY)
        self.log_text.tag_configure("warning", foreground=SOVRTheme.ACCENT_WARNING)
        self.log_text.tag_configure("error", foreground=SOVRTheme.ACCENT_ERROR)
        self.log_text.tag_configure("success", foreground=SOVRTheme.ACCENT_SUCCESS)

        self._log("SOVR GUI initialized", "info")

    def _build_status_bar(self):
        """Build status bar."""
        status_bar = ttk.Frame(self.main_frame)
        status_bar.pack(fill=tk.X, pady=(10, 0))

        self.status_label = ttk.Label(
            status_bar,
            text="Ready",
            style="Status.TLabel",
        )
        self.status_label.pack(side=tk.LEFT)

        # Progress bar (hidden by default)
        self.progress = ttk.Progressbar(
            status_bar,
            mode="indeterminate",
            length=200,
        )
        self.progress.pack(side=tk.RIGHT)
        self.progress.pack_forget()  # Hide initially

    # ========================================================================
    # EVENT HANDLERS
    # ========================================================================

    def _browse_project(self):
        """Open project browser dialog."""
        path = filedialog.askdirectory(title="Select Project Root")
        if path:
            self._set_project(Path(path))

    def _use_current_project(self):
        """Use current working directory as project."""
        self._set_project(PROJECT_ROOT)

    def _set_project(self, path: Path):
        """Set the current project."""
        self.project_root = path.resolve()
        self.project_var.set(str(self.project_root))
        self._log(f"Project set: {self.project_root}", "info")
        self._initialize_agents()
        self._run_self_audit()

    def _clear_task_placeholder(self, event):
        """Clear task input placeholder text."""
        current = self.task_input.get("1.0", tk.END).strip()
        if current == "Describe the development task you want to execute...":
            self.task_input.delete("1.0", tk.END)

    def _run_self_audit(self):
        """Run self-audit on startup or on demand."""
        if self.is_auditing:
            return

        self.is_auditing = True
        self._show_progress("Running self-audit...")
        self._log("Starting self-audit...", "info")

        # Run audit in background thread
        thread = threading.Thread(target=self._audit_thread, daemon=True)
        thread.start()

    def _audit_thread(self):
        """Background thread for self-audit."""
        try:
            project = self.project_root or PROJECT_ROOT

            # Initialize agents
            from app.codebase_indexer import CodebaseIndexer
            from app.oracle_analyzer import OracleAnalyzer
            from app.project_memory import ProjectMemory
            from app.temporal_inteligence import TemporalIntelligence

            # Index codebase
            indexer = CodebaseIndexer(str(project), quiet=True)
            indexer.index()
            stats = indexer.get_stats()

            self.message_bus.publish("audit", "indexer", {
                "total_files": stats["total_files"],
                "total_lines": stats["total_lines"],
            })

            # Run Oracle analysis
            oracle = OracleAnalyzer(str(project))
            report = oracle.run_full_analysis()

            self.message_bus.publish("audit", "oracle", {
                "score": report.score,
                "issues": [(i.severity, i.file_path, i.title) for i in report.issues[:20]],
                "recommendations": report.recommendations,
            })

            # Check memory
            memory = ProjectMemory(str(project))
            mem_stats = memory.get_stats()

            self.message_bus.publish("audit", "memory", mem_stats)

            # Check temporal
            temporal = TemporalIntelligence(str(project))
            temp_stats = temporal.get_stats()

            self.message_bus.publish("audit", "temporal", temp_stats)

            # Complete
            self.message_bus.publish("audit", "complete", {
                "success": True,
                "score": report.score,
            })

        except Exception as e:
            self.message_bus.publish("audit", "error", {"error": str(e)})

        finally:
            self.is_auditing = False

    def _initialize_agents(self):
        """Initialize all agents for current project."""
        if not self.project_root:
            return

        self._log("Initializing agents...", "info")

        thread = threading.Thread(target=self._init_agents_thread, daemon=True)
        thread.start()

    def _init_agents_thread(self):
        """Background thread for agent initialization."""
        try:
            from app.forge_agent import ForgeAgent
            from app.codebase_indexer import CodebaseIndexer
            from app.oracle_analyzer import OracleAnalyzer
            from app.temporal_inteligence import TemporalIntelligence
            from app.impact_analyzer import ImpactAnalyzer
            from app.project_memory import ProjectMemory
            from app.memory.memory_grid import MemoryGrid

            project = str(self.project_root)

            # Initialize each agent
            self.agents["indexer"] = CodebaseIndexer(project, quiet=True)
            self.agents["indexer"].index()
            self.message_bus.publish("agent_init", "CodebaseIndexer", {"status": "ready"})

            self.agents["oracle"] = OracleAnalyzer(project)
            self.message_bus.publish("agent_init", "OracleAnalyzer", {"status": "ready"})

            self.agents["temporal"] = TemporalIntelligence(project)
            self.message_bus.publish("agent_init", "TemporalIntelligence", {"status": "ready"})

            self.agents["memory"] = ProjectMemory(project)
            self.message_bus.publish("agent_init", "ProjectMemory", {"status": "ready"})

            self.agents["memgrid"] = MemoryGrid(project, quiet=True)
            self.message_bus.publish("agent_init", "MemoryGrid", {"status": "ready"})

            self.agents["impact"] = ImpactAnalyzer(
                project,
                indexer=self.agents["indexer"],
                oracle=self.agents["oracle"],
                temporal=self.agents["temporal"],
                memory=self.agents["memory"],
                quiet=True,
            )
            self.message_bus.publish("agent_init", "ImpactAnalyzer", {"status": "ready"})

            self.agents["forge"] = ForgeAgent(
                project,
                project_memory=self.agents["memory"],
                quiet=True,
            )
            self.message_bus.publish("agent_init", "ForgeAgent", {"status": "ready"})

            self.message_bus.publish("agent_init", "complete", {"status": "all_ready"})

        except Exception as e:
            self.message_bus.publish("agent_init", "error", {"error": str(e)})

    def _execute_task(self):
        """Execute the current task."""
        task = self.task_input.get("1.0", tk.END).strip()
        if not task or task == "Describe the development task you want to execute...":
            messagebox.showwarning("No Task", "Please enter a task description.")
            return

        if not self.project_root:
            messagebox.showwarning("No Project", "Please select a project first.")
            return

        self._show_progress("Executing task...")
        self._log(f"Executing task: {task[:50]}...", "info")

        # Clear output
        self.task_output.config(state=tk.NORMAL)
        self.task_output.delete("1.0", tk.END)
        self.task_output.insert("1.0", f"Executing task: {task}\n\n")
        self.task_output.config(state=tk.DISABLED)

        thread = threading.Thread(target=self._task_thread, args=(task,), daemon=True)
        thread.start()

    def _task_thread(self, task: str):
        """Background thread for task execution."""
        try:
            from dev_agent_coordinator import DevAgentCoordinator

            cluster = self.mode_var.get() == "cluster"

            coord = DevAgentCoordinator(
                project_root=str(self.project_root),
                quiet=True,
            )

            result = coord.run_task(task, cluster=cluster)

            self.message_bus.publish("task", "complete", {
                "success": result.success,
                "mode": result.mode,
                "strategy": result.strategy,
                "patches": result.final_patches,
                "metadata": result.metadata,
            })

        except Exception as e:
            self.message_bus.publish("task", "error", {"error": str(e)})

    def _agent_action(self, agent_name: str, action: str):
        """Handle agent action button click."""
        self._log(f"Agent action: {agent_name} -> {action}", "info")

        if not self.project_root:
            messagebox.showwarning("No Project", "Please select a project first.")
            return

        thread = threading.Thread(
            target=self._agent_action_thread,
            args=(agent_name, action),
            daemon=True,
        )
        thread.start()

    def _agent_action_thread(self, agent_name: str, action: str):
        """Background thread for agent actions."""
        try:
            result = None

            if agent_name == "OracleAnalyzer":
                if action == "Run Analysis":
                    oracle = self.agents.get("oracle")
                    if oracle:
                        report = oracle.run_full_analysis()
                        result = oracle.format_report(report)

            elif agent_name == "TemporalIntelligence":
                if action == "Analyze History":
                    temporal = self.agents.get("temporal")
                    if temporal:
                        stats = temporal.get_stats()
                        result = json.dumps(stats, indent=2)
                elif action == "Predict Bugs":
                    temporal = self.agents.get("temporal")
                    if temporal:
                        predictions = temporal.predict_future_bugs()
                        result = "\n".join([
                            f"- {p.file_path}: {p.reasoning} (confidence: {p.confidence:.0%})"
                            for p in predictions[:10]
                        ])

            elif agent_name == "CodebaseIndexer":
                if action == "Reindex":
                    indexer = self.agents.get("indexer")
                    if indexer:
                        indexer.index()
                        stats = indexer.get_stats()
                        result = json.dumps(stats, indent=2)

            if result:
                self.message_bus.publish("agent_result", agent_name, {"result": result})

        except Exception as e:
            self.message_bus.publish("agent_result", agent_name, {"error": str(e)})

    def _start_debate(self):
        """Start a debate."""
        issue = self.debate_issue.get("1.0", tk.END).strip()
        if not issue:
            messagebox.showwarning("No Issue", "Please enter an issue to debate.")
            return

        selected_personas = [p for p, var in self.persona_vars.items() if var.get()]
        if len(selected_personas) < 2:
            messagebox.showwarning("Not Enough Personas", "Select at least 2 personas.")
            return

        self._show_progress("Running debate...")
        self._log(f"Starting debate with {len(selected_personas)} personas", "info")

        thread = threading.Thread(
            target=self._debate_thread,
            args=(issue, selected_personas),
            daemon=True,
        )
        thread.start()

    def _debate_thread(self, issue: str, persona_names: List[str]):
        """Background thread for debate execution."""
        try:
            from debate_orchestrator import DebateOrchestrator
            from app.debate_personas import (
                ArchitectPersona,
                SafetyOfficerPersona,
                PerformanceEngineerPersona,
                MinimalistPersona,
                InnovatorPersona,
            )
            from app.LLM_caller import LLMSession

            # Map names to classes
            persona_map = {
                "Architect": ArchitectPersona,
                "SafetyOfficer": SafetyOfficerPersona,
                "PerformanceEngineer": PerformanceEngineerPersona,
                "Minimalist": MinimalistPersona,
                "Innovator": InnovatorPersona,
            }

            personas = [persona_map[name]() for name in persona_names if name in persona_map]

            # Create LLM backend
            session = LLMSession()

            def llm_backend(system_prompt: str, user_prompt: str) -> str:
                return session.complete(system_message=system_prompt, user_message=user_prompt)

            # Run debate
            rounds = int(self.rounds_var.get())
            orchestrator = DebateOrchestrator(
                llm_backend=llm_backend,
                personas=personas,
                max_rounds=rounds,
            )

            episode = orchestrator.run_debate(
                issue_description=issue,
                constraints="Focus on practical implementation.",
            )

            self.message_bus.publish("debate", "complete", {
                "episode": episode,
                "turns": [(t.round_index, t.persona_name, t.content) for t in episode.turns],
                "consensus": episode.consensus_summary,
                "dissent": episode.dissent_summary,
            })

        except Exception as e:
            self.message_bus.publish("debate", "error", {"error": str(e)})

    def _on_memory_category_select(self, event):
        """Handle memory category selection."""
        selection = self.memory_categories.curselection()
        if not selection:
            return

        category = self.memory_categories.get(selection[0])
        self._load_memory_category(category)

    def _load_memory_category(self, category: str):
        """Load memory content for category."""
        if not self.agents.get("memory"):
            self._update_memory_content("No memory loaded. Select a project first.")
            return

        memory = self.agents["memory"]
        content = ""

        try:
            if category == "Patterns":
                patterns = list(memory.patterns.values())
                if patterns:
                    content = json.dumps([{
                        "name": p.name,
                        "context": p.context[:100],
                        "confidence": p.confidence,
                    } for p in patterns], indent=2)
                else:
                    content = "No patterns recorded yet."

            elif category == "Decisions":
                decisions = list(memory.decisions.values())
                if decisions:
                    content = "\n\n".join([
                        f"[{d.title}]\n{d.decision}\nReason: {d.reason}"
                        for d in decisions
                    ])
                else:
                    content = "No decisions recorded yet."

            elif category == "Corrections":
                if memory.corrections:
                    content = json.dumps([{
                        "file": c.file_path,
                        "context": c.context[:100],
                    } for c in memory.corrections], indent=2)
                else:
                    content = "No corrections recorded yet."

            elif category == "Events":
                events = list(memory.load_events(limit=50))
                if events:
                    content = json.dumps(events[:20], indent=2, default=str)
                else:
                    content = "No events recorded yet."

            elif category == "Episodes":
                episodes = memory.get_episodes(limit=20)
                if episodes:
                    content = "\n\n".join([
                        f"Episode: {e.episode_id[:8]}...\n"
                        f"Files: {', '.join(e.file_paths[:3])}\n"
                        f"Success: {e.success}\n"
                        f"Duration: {e.duration_seconds:.1f}s"
                        for e in episodes
                    ])
                else:
                    content = "No episodes recorded yet."

            elif category == "Hotspots":
                memgrid = self.agents.get("memgrid")
                if memgrid:
                    hotspots = memgrid.get_hotspots(limit=20)
                    if hotspots:
                        content = "\n".join([
                            f"- {h.file_path}: impact={h.impact_score:.1f}, churn={h.churn_score:.1f}"
                            for h in hotspots
                        ])
                    else:
                        content = "No hotspots detected."
                else:
                    content = "MemoryGrid not initialized."

        except Exception as e:
            content = f"Error loading {category}: {e}"

        self._update_memory_content(content)

    def _update_memory_content(self, content: str):
        """Update memory content viewer."""
        self.memory_content.config(state=tk.NORMAL)
        self.memory_content.delete("1.0", tk.END)
        self.memory_content.insert("1.0", content)
        self.memory_content.config(state=tk.DISABLED)

    def _refresh_memory(self):
        """Refresh memory statistics."""
        if self.agents.get("memory"):
            stats = self.agents["memory"].get_stats()
            self.memory_stats_label.config(
                text=f"Patterns: {stats['patterns']} | Decisions: {stats['decisions']} | "
                     f"Events: {stats['events']} | Episodes: {stats['episodes']}"
            )

    def _refresh_metrics(self):
        """Refresh dashboard metrics."""
        self._run_self_audit()

    def _auto_fix_issues(self):
        """Attempt to auto-fix detected issues."""
        messagebox.showinfo(
            "Auto-Fix",
            "Auto-fix will analyze issues and generate patches.\n"
            "This feature uses the ForgeAgent to create fixes."
        )
        # TODO: Implement auto-fix logic

    def _export_report(self):
        """Export health report to file."""
        if not self.project_root:
            messagebox.showwarning("No Project", "Please select a project first.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Export Health Report",
        )

        if path:
            try:
                oracle = self.agents.get("oracle")
                if oracle:
                    report = oracle.run_full_analysis()
                    data = {
                        "score": report.score,
                        "issues": [
                            {
                                "severity": i.severity,
                                "category": i.category,
                                "file": i.file_path,
                                "title": i.title,
                                "description": i.description,
                            }
                            for i in report.issues
                        ],
                        "metrics": report.metrics,
                        "recommendations": report.recommendations,
                        "generated_at": datetime.now().isoformat(),
                    }

                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2)

                    self._log(f"Report exported to {path}", "success")
                    messagebox.showinfo("Export Complete", f"Report saved to:\n{path}")
            except Exception as e:
                self._log(f"Export failed: {e}", "error")
                messagebox.showerror("Export Failed", str(e))

    def _clear_logs(self):
        """Clear log viewer."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state=tk.DISABLED)
        self._log("Logs cleared", "info")

    def _export_logs(self):
        """Export logs to file."""
        path = filedialog.asksaveasfilename(
            defaultextension=".log",
            filetypes=[("Log files", "*.log"), ("Text files", "*.txt"), ("All files", "*.*")],
            title="Export Logs",
        )

        if path:
            try:
                content = self.log_text.get("1.0", tk.END)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                self._log(f"Logs exported to {path}", "success")
            except Exception as e:
                self._log(f"Log export failed: {e}", "error")

    # ========================================================================
    # UTILITY METHODS
    # ========================================================================

    def _log(self, message: str, level: str = "info"):
        """Add log entry."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        prefix = {"info": "INFO", "warning": "WARN", "error": "ERROR", "success": "OK"}.get(level, "INFO")

        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] [{prefix}] {message}\n", level)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def _show_progress(self, message: str):
        """Show progress indicator."""
        self.status_label.config(text=message)
        self.progress.pack(side=tk.RIGHT)
        self.progress.start(10)

    def _hide_progress(self):
        """Hide progress indicator."""
        self.progress.stop()
        self.progress.pack_forget()
        self.status_label.config(text="Ready")

    def _setup_message_handlers(self):
        """Set up message bus handlers."""
        def handle_audit(msg: GUIMessage):
            if msg.component == "indexer":
                self.files_card.value_label.config(text=str(msg.data["total_files"]))
                self._log(f"Indexed {msg.data['total_files']} files", "info")

            elif msg.component == "oracle":
                score = msg.data["score"]
                issues = msg.data["issues"]

                self.health_card.value_label.config(text=f"{score}/100")

                # Update health color
                if score >= 70:
                    self.health_card.value_label.config(foreground=SOVRTheme.ACCENT_SUCCESS)
                elif score >= 40:
                    self.health_card.value_label.config(foreground=SOVRTheme.ACCENT_WARNING)
                else:
                    self.health_card.value_label.config(foreground=SOVRTheme.ACCENT_ERROR)

                self.issues_card.value_label.config(text=str(len(issues)))

                # Populate issues tree
                for item in self.issues_tree.get_children():
                    self.issues_tree.delete(item)

                for severity, file_path, title in issues[:20]:
                    self.issues_tree.insert("", tk.END, values=(severity, file_path, title))

                # Update recommendations
                self.recommendations_text.config(state=tk.NORMAL)
                self.recommendations_text.delete("1.0", tk.END)
                self.recommendations_text.insert("1.0", "\n".join([
                    f"• {rec}" for rec in msg.data["recommendations"]
                ]))
                self.recommendations_text.config(state=tk.DISABLED)

                self._log(f"Oracle score: {score}/100 with {len(issues)} issues", "info")

            elif msg.component == "memory":
                self.memory_card.value_label.config(text=str(msg.data["events"]))

            elif msg.component == "complete":
                self._hide_progress()
                self._log("Self-audit complete", "success")

            elif msg.component == "error":
                self._hide_progress()
                self._log(f"Audit error: {msg.data['error']}", "error")

        def handle_task(msg: GUIMessage):
            self.task_output.config(state=tk.NORMAL)

            if msg.component == "complete":
                data = msg.data
                self.task_output.insert(tk.END, f"\n{'='*50}\n")
                self.task_output.insert(tk.END, f"Task completed!\n")
                self.task_output.insert(tk.END, f"Success: {data['success']}\n")
                self.task_output.insert(tk.END, f"Mode: {data['mode']}\n")
                self.task_output.insert(tk.END, f"Strategy: {data['strategy']}\n")

                if data['patches']:
                    self.task_output.insert(tk.END, f"\nPatched files:\n")
                    for path in data['patches'].keys():
                        self.task_output.insert(tk.END, f"  - {path}\n")

                self._hide_progress()
                self._log("Task completed", "success" if data['success'] else "warning")

            elif msg.component == "error":
                self.task_output.insert(tk.END, f"\nError: {msg.data['error']}\n")
                self._hide_progress()
                self._log(f"Task error: {msg.data['error']}", "error")

            self.task_output.see(tk.END)
            self.task_output.config(state=tk.DISABLED)

        def handle_debate(msg: GUIMessage):
            self.debate_transcript.config(state=tk.NORMAL)

            if msg.component == "complete":
                self.debate_transcript.delete("1.0", tk.END)

                for round_idx, persona, content in msg.data["turns"]:
                    self.debate_transcript.insert(tk.END, f"\n[Round {round_idx} - {persona}]\n")
                    self.debate_transcript.insert(tk.END, f"{content}\n")
                    self.debate_transcript.insert(tk.END, "-" * 50 + "\n")

                if msg.data["consensus"]:
                    self.debate_transcript.insert(tk.END, f"\n{'='*50}\n")
                    self.debate_transcript.insert(tk.END, f"CONSENSUS:\n{msg.data['consensus']}\n")

                if msg.data["dissent"]:
                    self.debate_transcript.insert(tk.END, f"\nDISSENT:\n{msg.data['dissent']}\n")

                self._hide_progress()
                self._log("Debate completed", "success")

            elif msg.component == "error":
                self.debate_transcript.insert(tk.END, f"\nError: {msg.data['error']}\n")
                self._hide_progress()
                self._log(f"Debate error: {msg.data['error']}", "error")

            self.debate_transcript.see(tk.END)
            self.debate_transcript.config(state=tk.DISABLED)

        def handle_agent_init(msg: GUIMessage):
            if msg.component == "complete":
                self._log("All agents initialized", "success")
            elif msg.component == "error":
                self._log(f"Agent init error: {msg.data['error']}", "error")
            else:
                self._log(f"{msg.component} ready", "info")

        def handle_agent_result(msg: GUIMessage):
            if "error" in msg.data:
                self._log(f"{msg.component} error: {msg.data['error']}", "error")
            else:
                self._log(f"{msg.component} completed", "success")
                # Show result in task output
                self.task_output.config(state=tk.NORMAL)
                self.task_output.insert(tk.END, f"\n[{msg.component}]\n{msg.data['result']}\n")
                self.task_output.see(tk.END)
                self.task_output.config(state=tk.DISABLED)

        self.message_bus.subscribe("audit", handle_audit)
        self.message_bus.subscribe("task", handle_task)
        self.message_bus.subscribe("debate", handle_debate)
        self.message_bus.subscribe("agent_init", handle_agent_init)
        self.message_bus.subscribe("agent_result", handle_agent_result)

    def run(self):
        """Run the application."""
        self._setup_message_handlers()
        self.root.mainloop()


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point for SOVR GUI."""
    app = SOVRApplication()
    app.run()


if __name__ == "__main__":
    main()
