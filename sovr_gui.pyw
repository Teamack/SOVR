#!/usr/bin/env python3
"""
SOVR GUI Launcher (No Console)
==============================

Launch the SOVR graphical user interface without a console window.
This file uses .pyw extension which tells Windows to use pythonw.exe
"""

import sys
import os
from pathlib import Path

# Ensure we're running from the right directory
PROJECT_ROOT = Path(__file__).parent.resolve()
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))

def main():
    """Main entry point for SOVR GUI."""
    try:
        from gui.main_window import SOVRApplication
        app = SOVRApplication()
        app.run()
    except Exception as e:
        # Show error in a message box since we have no console
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("SOVR Error", f"Failed to launch:\n{e}")
        root.destroy()

if __name__ == "__main__":
    main()
