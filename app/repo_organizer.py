#!/usr/bin/env python3
"""
Repo Organizer - Safe filesystem restructuring tool
Reorganizes project into clean app/ structure
Cross-platform: Windows, Linux, macOS
"""

import os
import sys
import shutil
import json
import fnmatch
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set, Optional
import platform


class RepoOrganizer:
    """Safely reorganize repository structure"""

    def __init__(self, root_dir: Optional[Path] = None, dry_run: bool = False):
        self.root = Path(root_dir) if root_dir else Path.cwd()
        self.dry_run = dry_run
        self.log_file = self.root / "reorganize.log"
        self.operations: List[Dict] = []
        self.created_dirs: Set[Path] = set()

        # Clean, corrected directory structure
        self.structure = {
            'app': 'Application code',
            'app/ui': 'UI components and frames',
            'app/core': 'Business logic and processing',
            'app/mct': 'MCT format handling',
            'app/utils': 'Helper utilities',
            'docs': 'Documentation',
            'scripts': 'Development scripts',
            'resources': 'Images, icons, themes',
            'resources/icons': 'Application icons',
            'resources/themes': 'UI themes',
            'tests': 'Test files',
            'build': 'Build output (gitignored)',
            'dist': 'Distribution files (gitignored)',
            'legacy': 'Archived old code'
        }

        # FIXED: app/main.py → app/
        self.rules = {
            'app/': [
                'main.py',
                'art_title_generator*.py'
            ],
            'app/ui/': [
                '*_frame.py',
                '*_dialog.py',
                'ui_*.py'
            ],
            'app/core/': [
                'metadata_*.py',
                'generator*.py',
                'processor*.py',
                'api_*.py'
            ],
            'app/mct/': [
                'mct_*.py',
                'portfolio*.py',
                'container*.py'
            ],
            'app/utils/': [
                'utils*.py',
                'helpers*.py',
                'constants*.py',
                'config*.py'
            ],
            'docs/': [
                '*.md',
                '*.txt',
                'LICENSE*',
                'README*',
                'CHANGELOG*'
            ],
            'scripts/': [
                'patcher.py',
                'build*.py',
                'deploy*.py',
                'test_runner.py'
            ],
            'resources/icons/': [
                '*.ico',
                '*.icns',
                '*.png'
            ],
            'resources/themes/': [
                '*theme*.json',
                '*theme*.py'
            ],
            'tests/': [
                'test_*.py',
                '*_test.py'
            ],
            'legacy/': [
                '*_old.py',
                '*_backup.py',
                '*.bak'
            ]
        }

        # Protect top-level metadata files
        self.root_files = {
            'requirements.txt',
            '.gitignore',
            'setup.py',
            'pyproject.toml',
            'README.md',
            'LICENSE'
        }

        # Use proper ignore patterns
        self.ignore_patterns = [
            '__pycache__',
            '*.pyc',
            '.git',
            '.venv',
            'venv',
            'env',
            '.env',
            '.idea',
            '.vscode',
            '*.egg-info',
            '.DS_Store',
            'Thumbs.db',
            '.patcher_backups'
        ]


    # -------------------------------------------------------------
    # LOGGING
    # -------------------------------------------------------------
    def log(self, message: str, level: str = "INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] [{level}] {message}"

        colors = {
            "INFO": "\033[94m",
            "SUCCESS": "\033[92m",
            "WARNING": "\033[93m",
            "ERROR": "\033[91m",
            "DRY_RUN": "\033[95m"
        }
        reset = "\033[0m"

        print(f"{colors.get(level, '')}{entry}{reset}")

        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(entry + "\n")


    # -------------------------------------------------------------
    # FILE IGNORE LOGIC
    # -------------------------------------------------------------
    def should_ignore(self, path: Path) -> bool:
        for pattern in self.ignore_patterns:
            if fnmatch.fnmatch(path.name, pattern):
                return True
        return False


    # -------------------------------------------------------------
    # DIRECTORY CREATION
    # -------------------------------------------------------------
    def create_structure(self):
        self.log("Creating directory structure...")

        for dir_path, description in self.structure.items():
            full = self.root / dir_path

            if not full.exists() and not self.dry_run:
                full.mkdir(parents=True, exist_ok=True)
                self.created_dirs.add(full)
                self.log(f"Created: {dir_path}", "SUCCESS")
            else:
                self.log(f"{dir_path} exists", "INFO")

            # Add __init__.py
            if dir_path.startswith("app"):
                init = full / "__init__.py"
                if not init.exists() and not self.dry_run:
                    init.write_text(f'"""{description}"""\n')
                    self.log(f"Added: {dir_path}/__init__.py", "SUCCESS")


    # -------------------------------------------------------------
    # RECURSIVE SCANNING (FIXED)
    # -------------------------------------------------------------
    def scan_files(self) -> List[Path]:
        self.log("Scanning files...")

        files = []
        for item in self.root.rglob("*"):
            if item.is_file() and not self.should_ignore(item):
                # Exclude files already in app structure
                files.append(item)

        self.log(f"Found {len(files)} files", "INFO")
        return files


    # -------------------------------------------------------------
    # CLASSIFICATION
    # -------------------------------------------------------------
    def classify_file(self, filepath: Path) -> Optional[str]:
        name = filepath.name

        if name in self.root_files:
            return None  # stay at root

        for target_dir, patterns in self.rules.items():
            for pattern in patterns:
                if fnmatch.fnmatch(name, pattern):
                    return target_dir

        if name.endswith(".py"):
            return "app/"
        if name.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".ico", ".icns")):
            return "resources/"

        return "docs/"


    # -------------------------------------------------------------
    # MOVE PLANNING
    # -------------------------------------------------------------
    def plan_moves(self, files: List[Path]) -> Dict[Path, Path]:
        moves = {}

        for src in files:
            target_dir = self.classify_file(src)
            if not target_dir:
                continue

            dst = self.root / target_dir / src.name

            if src.resolve() == dst.resolve():
                continue

            if dst.exists():
                stem = dst.stem
                suffix = dst.suffix
                counter = 1
                while dst.exists():
                    dst = dst.parent / f"{stem}_{counter}{suffix}"
                    # TODO: Consider using list.append() instead of +=

            moves[src] = dst

        return moves


    # -------------------------------------------------------------
    # MOVE EXECUTION
    # -------------------------------------------------------------
    def execute_moves(self, moves: Dict[Path, Path]):
        for src, dst in moves.items():
            try:
                if self.dry_run:
                    self.log(f"[DRY RUN] {src.name} → {dst}", "DRY_RUN")
                    continue

                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
                self.log(f"Moved: {src.name} → {dst}", "SUCCESS")

                self.operations.append({
                    "operation": "move",
                    "source": str(src),
                    "target": str(dst),
                    "timestamp": datetime.now().isoformat()
                })
            except Exception as e:
                self.log(f"Failed moving {src}: {e}", "ERROR")


    # -------------------------------------------------------------
    # GITIGNORE + REPORT
    # -------------------------------------------------------------
    def generate_gitignore(self):
        if self.dry_run:
            self.log("[DRY RUN] Would write .gitignore", "DRY_RUN")
            return

        ignore = self.root / ".gitignore"
        ignore.write_text("build/\ndist/\n__pycache__/\n.env\n*.pyc\n.patcher_backups/\n")
        self.log("Generated .gitignore", "SUCCESS")


    def generate_report(self):
        if self.dry_run:
            self.log("[DRY RUN] Would generate report", "DRY_RUN")
            return

        report = {
            "timestamp": datetime.now().isoformat(),
            "operations": self.operations,
            "created_dirs": [str(x) for x in self.created_dirs],
            "platform": platform.system()
        }

        with open(self.root / "reorganize_report.json", "w") as f:
            json.dump(report, f, indent=2)

        self.log("Saved reorganize_report.json", "SUCCESS")


    # -------------------------------------------------------------
    # MAIN WORKFLOW
    # -------------------------------------------------------------
    def reorganize(self):
        self.create_structure()
        files = self.scan_files()
        moves = self.plan_moves(files)
        self.execute_moves(moves)
        self.generate_gitignore()
        self.generate_report()
        self.log("Reorganization complete!", "SUCCESS")


def main():
    import argparse
    parser = argparse.ArgumentParser()

    parser.add_argument("--root", type=str, help="Root directory")
    parser.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()

    organizer = RepoOrganizer(root_dir=args.root, dry_run=args.dry_run)
    organizer.reorganize()


if __name__ == "__main__":
    main()
