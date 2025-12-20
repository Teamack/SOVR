"""
SOVR Startup Themes
===================

Awesome startup sequences with multiple theme options.
"""

import sys
import time
import random
from pathlib import Path
from typing import Optional

# Try to use rich for better output
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.table import Table
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False


class StartupTheme:
    """Base class for startup themes."""

    def __init__(self):
        self.console = Console() if HAS_RICH else None

    def clear_screen(self):
        """Clear the terminal."""
        print("\033[2J\033[H", end="")

    def print_slow(self, text: str, delay: float = 0.03):
        """Print text with typewriter effect."""
        for char in text:
            print(char, end="", flush=True)
            time.sleep(delay)
        print()

    def print_banner(self):
        """Print the startup banner."""
        raise NotImplementedError

    def print_system_info(self, project_root: Path):
        """Print system information."""
        raise NotImplementedError


class CyberTheme(StartupTheme):
    """Cyberpunk/Matrix style theme."""

    BANNER = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   ███████╗ ██████╗ ██╗   ██╗██████╗                              ║
║   ██╔════╝██╔═══██╗██║   ██║██╔══██╗                             ║
║   ███████╗██║   ██║██║   ██║██████╔╝                             ║
║   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗                             ║
║   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║                             ║
║   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝                             ║
║                                                                   ║
║   Self-Optimizing Versioning Repository                          ║
║   AI Development Department • v0.1.0                             ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""

    def print_banner(self):
        if HAS_RICH and self.console:
            self.clear_screen()
            text = Text(self.BANNER)
            text.stylize("bold cyan")
            self.console.print(text)
            self.console.print("[cyan]⚡ Initializing neural pathways...[/cyan]")
            time.sleep(0.3)
            self.console.print("[green]✓[/green] [dim]Memory grid online[/dim]")
            time.sleep(0.2)
            self.console.print("[green]✓[/green] [dim]Constitutional firewall active[/dim]")
            time.sleep(0.2)
            self.console.print("[green]✓[/green] [dim]Learning engine ready[/dim]")
            time.sleep(0.2)
            print()
        else:
            self.clear_screen()
            print("\033[36m" + self.BANNER + "\033[0m")
            print("\033[36m⚡ Initializing...\033[0m")
            time.sleep(0.5)
            print("\033[32m✓ Ready\033[0m\n")

    def print_system_info(self, project_root: Path):
        if HAS_RICH and self.console:
            table = Table(show_header=False, box=box.SIMPLE, border_style="cyan")
            table.add_column(style="cyan bold")
            table.add_column(style="white")

            table.add_row("🏠 Project", str(project_root))
            table.add_row("🧠 Mode", "Interactive Development")
            table.add_row("🔐 Security", "Constitutional Firewall Active")
            table.add_row("📚 Memory", ".devforge/")

            self.console.print(Panel(
                table,
                title="[bold cyan]SYSTEM STATUS[/bold cyan]",
                border_style="cyan"
            ))
            print()
        else:
            print(f"\033[36m🏠 Project:\033[0m {project_root}")
            print(f"\033[36m🧠 Mode:\033[0m Interactive Development")
            print(f"\033[36m🔐 Security:\033[0m Constitutional Firewall Active")
            print()


class MinimalTheme(StartupTheme):
    """Clean, minimal theme."""

    BANNER = """
    ╭───────────────────────────────────────╮
    │                                       │
    │   SOVR v0.1.0                         │
    │   Self-Optimizing Versioning Repo     │
    │                                       │
    │   Type 'help' for commands            │
    │   Type 'exit' to quit                 │
    │                                       │
    ╰───────────────────────────────────────╯
"""

    def print_banner(self):
        self.clear_screen()
        if HAS_RICH and self.console:
            self.console.print(self.BANNER, style="bold white")
        else:
            print(self.BANNER)

    def print_system_info(self, project_root: Path):
        if HAS_RICH and self.console:
            self.console.print(f"[dim]Working in:[/dim] {project_root}\n")
        else:
            print(f"Working in: {project_root}\n")


class RetroTheme(StartupTheme):
    """80s/Retro ASCII theme."""

    BANNER = """
    ═══════════════════════════════════════════════════════════

      ██████  ██████  ██    ██ ██████
     ██      ██    ██ ██    ██ ██   ██
     ███████ ██    ██ ██    ██ ██████
          ██ ██    ██  ██  ██  ██   ██
     ██████   ██████    ████   ██   ██

     S E L F - O P T I M I Z I N G   V E R S I O N I N G

     🚀 AI Development Department
     ⚡ Learning Engine v0.1.0
     🔥 Constitutional Safety ON

    ═══════════════════════════════════════════════════════════
"""

    def print_banner(self):
        self.clear_screen()
        if HAS_RICH and self.console:
            self.console.print(self.BANNER, style="bold magenta")

            # Animated loading
            with self.console.status("[magenta]◢ Booting systems...[/magenta]"):
                time.sleep(0.8)

            self.console.print("[green]✓[/green] All systems operational\n")
        else:
            print("\033[35m" + self.BANNER + "\033[0m")
            print("⚙ Loading...", end="", flush=True)
            time.sleep(0.8)
            print(" \033[32m✓\033[0m\n")

    def print_system_info(self, project_root: Path):
        if HAS_RICH and self.console:
            info_text = Text()
            info_text.append("▸ ", style="magenta bold")
            info_text.append("Project: ", style="white")
            info_text.append(str(project_root), style="cyan")
            self.console.print(info_text)

            info_text2 = Text()
            info_text2.append("▸ ", style="magenta bold")
            info_text2.append("Ready for development\n", style="green")
            self.console.print(info_text2)
        else:
            print(f"▸ Project: {project_root}")
            print("▸ Ready for development\n")


class HackerTheme(StartupTheme):
    """Elite hacker style."""

    def print_banner(self):
        self.clear_screen()

        if HAS_RICH and self.console:
            # Matrix-style cascade
            self.console.print("[green]" + "█" * 70 + "[/green]")

            banner_lines = [
                "",
                "   ███████╗ ██████╗ ██╗   ██╗██████╗ ",
                "   ██╔════╝██╔═══██╗██║   ██║██╔══██╗",
                "   ███████╗██║   ██║██║   ██║██████╔╝",
                "   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗",
                "   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║",
                "   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝",
                "",
                "   [ SELF-OPTIMIZING VERSIONING REPOSITORY ]",
                "   [ AI DEVELOPMENT DEPARTMENT v0.1.0 ]",
                "",
            ]

            for line in banner_lines:
                self.console.print(line, style="bold green")
                time.sleep(0.05)

            self.console.print("[green]" + "█" * 70 + "[/green]\n")

            # Boot sequence
            boot_messages = [
                ("⚡", "Initializing quantum processors", 0.15),
                ("🔐", "Activating constitutional firewall", 0.15),
                ("🧠", "Loading neural network matrices", 0.15),
                ("📊", "Syncing memory grid", 0.15),
                ("✨", "Calibrating learning algorithms", 0.15),
                ("🚀", "System ready - SOVR online", 0.2),
            ]

            for emoji, msg, delay in boot_messages:
                self.console.print(f"[green]{emoji}[/green] [dim]{msg}...[/dim]")
                time.sleep(delay)

            print()
        else:
            print("\033[32m" + "█" * 70 + "\033[0m")
            print("\033[32;1m")
            print("   ███████╗ ██████╗ ██╗   ██╗██████╗ ")
            print("   ██╔════╝██╔═══██╗██║   ██║██╔══██╗")
            print("   ███████╗██║   ██║██║   ██║██████╔╝")
            print("   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗")
            print("   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║")
            print("   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝")
            print("\033[0m")
            print("\033[32m   [ AI DEVELOPMENT DEPARTMENT v0.1.0 ]\033[0m")
            print("\033[32m" + "█" * 70 + "\033[0m\n")

            print("\033[32m⚡ Initializing...\033[0m")
            time.sleep(0.5)
            print("\033[32m✓ Ready\033[0m\n")

    def print_system_info(self, project_root: Path):
        if HAS_RICH and self.console:
            panel_content = f"""[green]▸[/green] [white]ROOT:[/white] {project_root}
[green]▸[/green] [white]MODE:[/white] Interactive Development
[green]▸[/green] [white]AUTH:[/white] Constitutional Firewall [green]ACTIVE[/green]
[green]▸[/green] [white]MEM:[/white] .devforge/ [cyan](Learning Enabled)[/cyan]"""

            self.console.print(Panel(
                panel_content,
                title="[green][ SYSTEM INFO ][/green]",
                border_style="green",
                box=box.DOUBLE
            ))
            print()
        else:
            print(f"\033[32m▸\033[0m ROOT: {project_root}")
            print(f"\033[32m▸\033[0m MODE: Interactive Development")
            print(f"\033[32m▸\033[0m AUTH: Constitutional Firewall \033[32mACTIVE\033[0m")
            print()


class NeonTheme(StartupTheme):
    """Vibrant neon colors."""

    def print_banner(self):
        self.clear_screen()

        if HAS_RICH and self.console:
            banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║     ██████╗ ██████╗ ██╗   ██╗██████╗                    ║
    ║    ██╔════╝██╔═══██╗██║   ██║██╔══██╗                   ║
    ║    ███████╗██║   ██║██║   ██║██████╔╝                   ║
    ║    ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗                   ║
    ║    ███████║╚██████╔╝ ╚████╔╝ ██║  ██║                   ║
    ║    ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝                   ║
    ║                                                          ║
    ║    🌟 Self-Optimizing Versioning Repository 🌟          ║
    ║    ✨ AI Development Department v0.1.0 ✨               ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
"""
            # Cycle through neon colors
            colors = ["magenta", "cyan", "yellow", "green", "blue"]
            color = random.choice(colors)

            self.console.print(banner, style=f"bold {color}")
            self.console.print(f"[{color}]━[/] " * 30)
            print()
        else:
            print("\033[35;1m")  # Magenta bold
            print("    ██████╗ ██████╗ ██╗   ██╗██████╗ ")
            print("   ██╔════╝██╔═══██╗██║   ██║██╔══██╗")
            print("   ███████╗██║   ██║██║   ██║██████╔╝")
            print("   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗")
            print("   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║")
            print("   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝")
            print("\033[0m")
            print("\033[35m   AI Development Department v0.1.0\033[0m\n")

    def print_system_info(self, project_root: Path):
        if HAS_RICH and self.console:
            self.console.print(f"[magenta bold]◆[/magenta bold] Project: [cyan]{project_root}[/cyan]")
            self.console.print(f"[magenta bold]◆[/magenta bold] Status: [green]Ready[/green]\n")
        else:
            print(f"◆ Project: {project_root}")
            print("◆ Status: Ready\n")


# Theme registry
THEMES = {
    "cyber": CyberTheme,
    "minimal": MinimalTheme,
    "retro": RetroTheme,
    "hacker": HackerTheme,
    "neon": NeonTheme,
}


def show_startup(
    theme: str = "hacker",
    project_root: Optional[Path] = None,
    show_tips: bool = True
):
    """
    Show awesome startup sequence.

    Args:
        theme: Theme name (cyber, minimal, retro, hacker, neon, random)
        project_root: Project root path
        show_tips: Whether to show usage tips
    """
    # Random theme selection
    if theme == "random":
        theme = random.choice(list(THEMES.keys()))

    # Get theme class
    theme_class = THEMES.get(theme, HackerTheme)
    theme_obj = theme_class()

    # Show banner
    theme_obj.print_banner()

    # Show system info
    if project_root:
        theme_obj.print_system_info(project_root)

    # Show tips
    if show_tips:
        if HAS_RICH and theme_obj.console:
            tips = [
                "[cyan]help[/cyan] - Show available commands",
                "[cyan]exit[/cyan] or [cyan]quit[/cyan] - Exit SOVR",
                "[cyan]/sovr summary[/cyan] - View learned patterns",
            ]
            theme_obj.console.print("[bold]Quick Tips:[/bold]")
            for tip in tips:
                theme_obj.console.print(f"  • {tip}")
            print()
        else:
            print("Quick Tips:")
            print("  • help - Show available commands")
            print("  • exit or quit - Exit SOVR")
            print("  • /sovr summary - View learned patterns")
            print()
