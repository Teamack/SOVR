#!/usr/bin/env python3
"""
setup_nuclear.py - Automated setup for SOVR Nuclear Arsenal
"""

import subprocess
import sys
from pathlib import Path
import shutil


def print_header(text):
    print("\n" + "=" * 70)
    print(text)
    print("=" * 70 + "\n")


def run_command(cmd, description):
    """Run command and report status"""
    print(f"⏳ {description}...")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✅ {description} - SUCCESS")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - FAILED")
        print(f"   Error: {e.stderr}")
        return False


def main():
    print_header("SOVR v2.0 - Nuclear Arsenal Setup")
    
    root = Path.cwd()
    
    # Check Python version
    print("🔍 Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 11):
        print("❌ Python 3.11+ required")
        print(f"   Current version: {version.major}.{version.minor}")
        sys.exit(1)
    print(f"✅ Python {version.major}.{version.minor} detected")
    
    # Check if we're in a git repo
    print("\n🔍 Checking git repository...")
    git_dir = root / ".git"
    if git_dir.exists():
        print("✅ Git repository detected")
    else:
        print("⚠️  No git repository found")
        print("   Temporal Intelligence will be limited")
        proceed = input("   Continue anyway? [Y/n]: ").strip().lower()
        if proceed == 'n':
            sys.exit(0)
    
    # Install core dependencies
    print_header("Installing Dependencies")
    
    dependencies = [
        (["pip", "install", "-e", "."], "Core SOVR"),
        (["pip", "install", "gitpython"], "Git integration"),
    ]
    
    for cmd, desc in dependencies:
        if not run_command(cmd, desc):
            print("\n⚠️  Some dependencies failed to install")
            print("   You can continue, but some features may not work")
    
    # Copy nuclear files to project root
    print_header("Installing Nuclear Arsenal Files")
    
    nuclear_files = [
        "temporal_intelligence.py",
        "oracle_analyzer.py",
        "expert_assistant.py",
        "impact_analyzer.py",
        "execution_simulator.py",
        "dev_agent_coordinator_nuclear.py"
    ]
    
    for filename in nuclear_files:
        src = Path(__file__).parent / filename
        dst = root / filename
        
        if src.exists():
            shutil.copy2(src, dst)
            print(f"✅ Installed {filename}")
        else:
            print(f"⚠️  {filename} not found, skipping")
    
    # Initialize .devforge directory
    print_header("Initializing Project Memory")
    
    devforge_dir = root / ".devforge"
    devforge_dir.mkdir(exist_ok=True)
    print(f"✅ Created {devforge_dir}")
    
    # Create subdirectories
    (devforge_dir / "temporal_cache").mkdir(exist_ok=True)
    (devforge_dir / "oracle_cache").mkdir(exist_ok=True)
    (devforge_dir / "impact_cache").mkdir(exist_ok=True)
    print("✅ Created cache directories")
    
    # Run initial indexing
    print_header("Running Initial Analysis")
    
    try:
        print("📊 Indexing codebase...")
        from codebase_indexer import CodebaseIndexer
        indexer = CodebaseIndexer(str(root))
        indexer.index()
        stats = indexer.get_stats()
        print(f"✅ Indexed {stats['total_files']} files ({stats['total_lines']:,} lines)")
    except Exception as e:
        print(f"⚠️  Indexing failed: {e}")
    
    # Setup complete
    print_header("Setup Complete!")
    
    print("🎉 SOVR v2.0 Nuclear Arsenal is ready!")
    print()
    print("Quick start:")
    print("  python dev_agent_coordinator_nuclear.py")
    print()
    print("Or use the command:")
    print("  sovr-nuclear")
    print()
    print("Run 'oracle' command for your first health check:")
    print("  dev-nuclear> oracle")
    print()
    print("For full documentation, see: README_NUCLEAR.md")
    print()
    print("=" * 70)


if __name__ == "__main__":
    main()
