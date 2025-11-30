#!/usr/bin/env python3
"""
execution_simulator.py - The Test Chamber
Simulates code changes before applying them, catches issues early
"""

import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
import ast


@dataclass
class SimulationResult:
    """Result of code simulation"""
    success: bool
    compilation_passed: bool
    tests_passed: bool
    test_output: str
    syntax_errors: List[str]
    warnings: List[str]
    performance_delta: Optional[str]
    recommendation: str


class ExecutionSimulator:
    """Simulate code changes in isolated environment"""

    def __init__(self, project_root: str):
        self.root = Path(project_root).resolve()
        self.temp_dir = None
    
    # ================================================================
    # MAIN SIMULATION
    # ================================================================
    
    def simulate_changes(self, patches: List[str]) -> SimulationResult:
        """Simulate applying patches without modifying actual code"""
        print("🧪 Creating simulation environment...")
        
        # Create temporary copy of project
        self.temp_dir = self._create_sandbox()
        
        if not self.temp_dir:
            return SimulationResult(
                success=False,
                compilation_passed=False,
                tests_passed=False,
                test_output="Failed to create sandbox",
                syntax_errors=["Cannot create temporary environment"],
                warnings=[],
                performance_delta=None,
                recommendation="Fix sandbox creation issues"
            )
        
        try:
            # Apply patches to sandbox
            print("📝 Applying patches to sandbox...")
            apply_success = self._apply_patches_to_sandbox(patches)
            
            if not apply_success:
                return SimulationResult(
                    success=False,
                    compilation_passed=False,
                    tests_passed=False,
                    test_output="Patch application failed",
                    syntax_errors=["Patches could not be applied"],
                    warnings=[],
                    performance_delta=None,
                    recommendation="Review patch format"
                )
            
            # Check compilation
            print("🔍 Checking Python syntax...")
            compilation_passed, syntax_errors = self._check_compilation()
            
            if not compilation_passed:
                return SimulationResult(
                    success=False,
                    compilation_passed=False,
                    tests_passed=False,
                    test_output="",
                    syntax_errors=syntax_errors,
                    warnings=[],
                    performance_delta=None,
                    recommendation="Fix syntax errors before applying"
                )
            
            # Run tests
            print("🧪 Running tests...")
            tests_passed, test_output = self._run_tests()
            
            # Check warnings
            warnings = self._check_warnings()
            
            # Generate recommendation
            if compilation_passed and tests_passed:
                recommendation = "✅ Safe to apply - all checks passed"
            elif compilation_passed:
                recommendation = "⚠️  Tests failed - review changes carefully"
            else:
                recommendation = "❌ Do not apply - fix compilation errors first"
            
            return SimulationResult(
                success=compilation_passed,
                compilation_passed=compilation_passed,
                tests_passed=tests_passed,
                test_output=test_output,
                syntax_errors=syntax_errors,
                warnings=warnings,
                performance_delta=None,  # Would require profiling
                recommendation=recommendation
            )
        
        finally:
            # Cleanup
            self._cleanup_sandbox()
    
    # ================================================================
    # SANDBOX MANAGEMENT
    # ================================================================
    
    def _create_sandbox(self) -> Optional[Path]:
        """Create temporary copy of project"""
        try:
            temp_dir = Path(tempfile.mkdtemp(prefix="devagent_sim_"))
            
            # Copy Python files only (not node_modules, .git, etc.)
            for py_file in self.root.rglob("*.py"):
                if self._should_ignore(py_file):
                    continue
                
                rel_path = py_file.relative_to(self.root)
                dest_file = temp_dir / rel_path
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(py_file, dest_file)
            
            # Copy test files
            test_dir = self.root / "tests"
            if test_dir.exists():
                dest_test_dir = temp_dir / "tests"
                if dest_test_dir.exists():
                    shutil.rmtree(dest_test_dir)
                shutil.copytree(test_dir, dest_test_dir, ignore=shutil.ignore_patterns("__pycache__"))
            
            # Copy requirements if exists
            req_file = self.root / "requirements.txt"
            if req_file.exists():
                shutil.copy2(req_file, temp_dir / "requirements.txt")
            
            return temp_dir
        
        except Exception as e:
            print(f"❌ Sandbox creation failed: {e}")
            return None
    
    def _cleanup_sandbox(self):
        """Remove temporary sandbox"""
        if self.temp_dir and self.temp_dir.exists():
            try:
                shutil.rmtree(self.temp_dir)
                print("🧹 Cleaned up sandbox")
            except Exception as e:
                print(f"⚠️  Cleanup warning: {e}")
    
    # ================================================================
    # PATCH APPLICATION
    # ================================================================
    
    def _apply_patches_to_sandbox(self, patches: List[str]) -> bool:
        """Apply patches to sandbox environment"""
        # Find patcher
        patcher_path = self.root / "patcher.py"
        
        if not patcher_path.exists():
            print("❌ patcher.py not found")
            return False
        
        # Copy patcher to sandbox
        shutil.copy2(patcher_path, self.temp_dir / "patcher.py")
        
        # Prepare patch text
        patch_text = "\n\n".join(patches)
        
        try:
            process = subprocess.Popen(
                ["python", "patcher.py"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                cwd=str(self.temp_dir)
            )
            
            stdout, stderr = process.communicate(input=patch_text, timeout=30)
            
            if process.returncode != 0:
                print(f"❌ Patch application failed:\n{stderr}")
                return False
            
            return True
        
        except subprocess.TimeoutExpired:
            print("❌ Patch application timed out")
            process.kill()
            return False
        except Exception as e:
            print(f"❌ Patch application error: {e}")
            return False
    
    # ================================================================
    # VALIDATION
    # ================================================================
    
    def _check_compilation(self) -> tuple:
        """Check if all Python files compile"""
        syntax_errors = []
        
        for py_file in self.temp_dir.rglob("*.py"):
            if self._should_ignore(py_file):
                continue
            
            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    ast.parse(content, filename=str(py_file))
            except SyntaxError as e:
                rel_path = py_file.relative_to(self.temp_dir)
                syntax_errors.append(f"{rel_path}:{e.lineno}: {e.msg}")
            except Exception as e:
                rel_path = py_file.relative_to(self.temp_dir)
                syntax_errors.append(f"{rel_path}: {str(e)}")
        
        return (len(syntax_errors) == 0, syntax_errors)
    
    def _run_tests(self) -> tuple:
        """Run test suite in sandbox"""
        test_dir = self.temp_dir / "tests"
        
        if not test_dir.exists():
            return (True, "No tests found")
        
        try:
            # Try pytest first
            result = subprocess.run(
                ["python", "-m", "pytest", "tests/", "-v"],
                capture_output=True,
                text=True,
                cwd=str(self.temp_dir),
                timeout=60
            )
            
            if result.returncode == 0:
                return (True, result.stdout)
            else:
                return (False, result.stdout + "\n" + result.stderr)
        
        except FileNotFoundError:
            # pytest not installed, try unittest
            try:
                result = subprocess.run(
                    ["python", "-m", "unittest", "discover", "-s", "tests", "-v"],
                    capture_output=True,
                    text=True,
                    cwd=str(self.temp_dir),
                    timeout=60
                )
                
                if result.returncode == 0:
                    return (True, result.stdout)
                else:
                    return (False, result.stdout + "\n" + result.stderr)
            except Exception as e:
                return (False, f"Test execution failed: {e}")
        
        except subprocess.TimeoutExpired:
            return (False, "Tests timed out after 60 seconds")
        except Exception as e:
            return (False, f"Test execution error: {e}")
    
    def _check_warnings(self) -> List[str]:
        """Check for potential warnings"""
        warnings = []
        
        for py_file in self.temp_dir.rglob("*.py"):
            if self._should_ignore(py_file):
                continue
            
            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Check for common issues
                if "print(" in content and "debug" not in py_file.name.lower():
                    warnings.append(f"{py_file.name}: Contains print statements (consider logging)")
                
                if "TODO" in content or "FIXME" in content:
                    warnings.append(f"{py_file.name}: Contains TODO/FIXME comments")
                
                if "import *" in content:
                    warnings.append(f"{py_file.name}: Uses wildcard imports")
            
            except Exception:
                pass
        
        return warnings
    
    # ================================================================
    # FORMATTING
    # ================================================================
    
    def format_result(self, result: SimulationResult) -> str:
        """Format simulation result as readable text"""
        lines = []
        
        lines.append("=" * 70)
        lines.append("SIMULATION RESULTS")
        lines.append("=" * 70)
        lines.append("")
        
        # Overall status
        if result.success:
            lines.append("✅ SIMULATION PASSED")
        else:
            lines.append("❌ SIMULATION FAILED")
        lines.append("")
        
        # Compilation
        if result.compilation_passed:
            lines.append("✅ Compilation: PASSED")
        else:
            lines.append("❌ Compilation: FAILED")
            if result.syntax_errors:
                lines.append("\nSyntax Errors:")
                for error in result.syntax_errors[:5]:
                    lines.append(f"  {error}")
        lines.append("")
        
        # Tests
        if result.tests_passed:
            lines.append("✅ Tests: PASSED")
        else:
            lines.append("⚠️  Tests: FAILED or NOT RUN")
        
        if result.test_output:
            lines.append("\nTest Output (last 20 lines):")
            test_lines = result.test_output.split("\n")
            for line in test_lines[-20:]:
                lines.append(f"  {line}")
        lines.append("")
        
        # Warnings
        if result.warnings:
            lines.append(f"⚠️  Warnings ({len(result.warnings)}):")
            for warning in result.warnings[:5]:
                lines.append(f"  {warning}")
            lines.append("")
        
        # Recommendation
        lines.append(f"📋 RECOMMENDATION:")
        lines.append(f"  {result.recommendation}")
        lines.append("")
        
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    # ================================================================
    # UTILITIES
    # ================================================================
    
    def _should_ignore(self, path: Path) -> bool:
        """Check if path should be ignored"""
        ignore_patterns = {
            "__pycache__", ".git", ".venv", "venv", "env",
            "build", "dist", ".egg-info", ".patcher_backups",
            "node_modules", ".devforge"
        }
        
        for pattern in ignore_patterns:
            if pattern in path.parts:
                return True
        
        return False


if __name__ == "__main__":
    import sys
    
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    
    print("🧪 Execution Simulator Test")
    simulator = ExecutionSimulator(repo)
    
    # Test with empty patches
    result = simulator.simulate_changes([])
    print("\n" + simulator.format_result(result))