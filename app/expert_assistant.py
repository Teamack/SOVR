#!/usr/bin/env python3
"""
expert_assistant.py - Zero-Context Collaboration
Instant onboarding, architectural guidance, pattern teaching
"""

from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass
import ast
import re


@dataclass
class OnboardingGuide:
    """Complete onboarding guide for a task"""
    task_description: str
    architectural_context: Dict[str, str]
    relevant_patterns: List[str]
    code_examples: List[str]
    common_pitfalls: List[str]
    test_requirements: List[str]
    scaffolding_code: Optional[str]
    estimated_time: str


@dataclass
class ArchitecturalComponent:
    """Description of an architectural component"""
    name: str
    file_path: str
    purpose: str
    dependencies: List[str]
    usage_example: str
    key_methods: List[str]


class ExpertAssistant:
    """AI expert that onboards developers instantly"""

    def __init__(self, project_root: str, project_memory, temporal_intelligence):
        self.root = Path(project_root).resolve()
        self.memory = project_memory
        self.temporal = temporal_intelligence
        
        # Build component map
        self.components: Dict[str, ArchitecturalComponent] = {}
        self._map_architecture()
    
    # ================================================================
    # ARCHITECTURE MAPPING
    # ================================================================
    
    def _map_architecture(self):
        """Build a map of architectural components"""
        for py_file in self.root.rglob("*.py"):
            if self._should_ignore(py_file):
                continue
            
            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    tree = ast.parse(content, filename=str(py_file))
            except (SyntaxError, UnicodeDecodeError):
                continue
            
            rel_path = str(py_file.relative_to(self.root))
            
            # Extract classes
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    component = self._analyze_class(node, rel_path, content)
                    if component:
                        self.components[component.name] = component
    
    def _analyze_class(self, node: ast.ClassDef, file_path: str, content: str) -> Optional[ArchitecturalComponent]:
        """Analyze a class to understand its architectural role"""
        # Extract docstring
        docstring = ast.get_docstring(node) or "No description available"
        
        # Extract methods
        methods = []
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                methods.append(item.name)
        
        # Find imports (dependencies)
        lines = content.split("\n")
        imports = []
        for line in lines[:50]:  # Check first 50 lines
            if line.strip().startswith(("import ", "from ")):
                imports.append(line.strip())
        
        # Generate usage example
        usage_example = f"from {file_path.replace('/', '.').replace('.py', '')} import {node.name}\n"
        
        if "__init__" in methods:
            usage_example += f"instance = {node.name}()"
        
        component = ArchitecturalComponent(
            name=node.name,
            file_path=file_path,
            purpose=docstring.split("\n")[0],  # First line of docstring
            dependencies=imports[:5],  # Top 5 imports
            usage_example=usage_example,
            key_methods=methods[:10]  # Top 10 methods
        )
        
        return component
    
    # ================================================================
    # ONBOARDING GENERATION
    # ================================================================
    
    def generate_onboarding_guide(self, task_description: str) -> OnboardingGuide:
        """Generate complete onboarding guide for a task"""
        print(f"🎓 Generating onboarding guide for: {task_description}")
        
        # Extract keywords from task
        keywords = self._extract_keywords(task_description)
        
        # Find relevant components
        relevant_components = self._find_relevant_components(keywords)
        
        # Get architectural context
        arch_context = self._build_architectural_context(relevant_components)
        
        # Get relevant patterns from memory
        patterns = self._get_relevant_patterns(keywords)
        
        # Get code examples from history
        examples = self._get_code_examples(keywords)
        
        # Get common pitfalls
        pitfalls = self._get_common_pitfalls(relevant_components)
        
        # Get test requirements
        test_reqs = self._get_test_requirements(relevant_components)
        
        # Generate scaffolding
        scaffolding = self._generate_scaffolding(task_description, relevant_components)
        
        # Estimate time
        estimated_time = self._estimate_time(task_description)
        
        guide = OnboardingGuide(
            task_description=task_description,
            architectural_context=arch_context,
            relevant_patterns=patterns,
            code_examples=examples,
            common_pitfalls=pitfalls,
            test_requirements=test_reqs,
            scaffolding_code=scaffolding,
            estimated_time=estimated_time
        )
        
        return guide
    
    def _extract_keywords(self, task: str) -> List[str]:
        """Extract meaningful keywords from task description"""
        # Remove common words
        stop_words = {
            "add", "create", "update", "delete", "modify", "implement",
            "a", "an", "the", "to", "for", "in", "on", "at", "is", "are"
        }
        
        words = re.findall(r'\w+', task.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        return keywords
    
    def _find_relevant_components(self, keywords: List[str]) -> List[ArchitecturalComponent]:
        """Find components relevant to keywords"""
        relevant = []
        
        for component in self.components.values():
            # Check if keywords appear in component name or purpose
            component_text = (component.name + " " + component.purpose + " " + component.file_path).lower()
            
            matches = sum(1 for kw in keywords if kw in component_text)
            
            if matches > 0:
                relevant.append(component)
        
        # Sort by relevance
        return sorted(relevant, key=lambda c: sum(
            1 for kw in keywords if kw in (c.name + " " + c.purpose).lower()
        ), reverse=True)[:5]
    
    def _build_architectural_context(self, components: List[ArchitecturalComponent]) -> Dict[str, str]:
        """Build architectural context from components"""
        context = {}
        
        for component in components:
            context[component.name] = (
                f"Location: {component.file_path}\n"
                f"Purpose: {component.purpose}\n"
                f"Key methods: {', '.join(component.key_methods[:5])}\n"
                f"Usage:\n{component.usage_example}"
            )
        
        return context
    
    def _get_relevant_patterns(self, keywords: List[str]) -> List[str]:
        """Get relevant patterns from project memory"""
        if not self.memory:
            return ["No patterns available (memory not initialized)"]
        
        patterns = []
        
        # Get decisions
        for decision in self.memory.decisions.values():
            decision_text = (decision.title + " " + decision.decision).lower()
            if any(kw in decision_text for kw in keywords):
                patterns.append(
                    f"DECISION: {decision.title}\n"
                    f"  {decision.decision}\n"
                    f"  Reason: {decision.reason}"
                )
        
        # Get code patterns
        for pattern in self.memory.patterns.values():
            if pattern.confidence >= 0.7:
                pattern_text = (pattern.name + " " + pattern.context).lower()
                if any(kw in pattern_text for kw in keywords):
                    patterns.append(
                        f"PATTERN: {pattern.name}\n"
                        f"  Context: {pattern.context}\n"
                        f"  Use: {pattern.human_version[:100]}..."
                    )
        
        # Get preferences
        if self.memory.preferences:
            patterns.append("\nPREFERENCES:")
            for key, value in self.memory.preferences.items():
                patterns.append(f"  {key}: {value}")
        
        return patterns if patterns else ["No specific patterns found"]
    
    def _get_code_examples(self, keywords: List[str]) -> List[str]:
        """Get relevant code examples from git history"""
        if not self.temporal:
            return ["No examples available (temporal intelligence not initialized)"]
        
        examples = []
        
        try:
            files = self.temporal._run_git("ls-files", "*.py").split("\n")
        except RuntimeError:
            return ["Git history not available"]
        
        for file_path in files[:10]:  # Check first 10 files
            if not file_path:
                continue
            
            if any(kw in file_path.lower() for kw in keywords):
                history = self.temporal.get_file_history(file_path)
                
                if history:
                    examples.append(
                        f"EXAMPLE: {file_path}\n"
                        f"  Last change: {history[0].message}\n"
                        f"  Author: {history[0].author}"
                    )
        
        return examples if examples else ["No relevant examples found"]
    
    def _get_common_pitfalls(self, components: List[ArchitecturalComponent]) -> List[str]:
        """Get common pitfalls from corrections history"""
        if not self.memory:
            return ["No pitfall data available"]
        
        pitfalls = []
        
        # Get corrections related to these components
        for correction in self.memory.corrections[-10:]:  # Last 10 corrections
            if any(comp.file_path in correction.file_path for comp in components):
                pitfalls.append(
                    f"⚠️  Common mistake in {correction.file_path}:\n"
                    f"  Context: {correction.context}\n"
                    f"  Fix: Changed from '{correction.ai_code[:50]}...' "
                    f"to '{correction.human_code[:50]}...'"
                )
        
        if not pitfalls:
            pitfalls = ["No recorded pitfalls yet"]
        
        return pitfalls
    
    def _get_test_requirements(self, components: List[ArchitecturalComponent]) -> List[str]:
        """Determine what tests are needed"""
        requirements = []
        
        for component in components:
            test_file = component.file_path.replace(".py", "_test.py")
            test_file_alt = "test_" + Path(component.file_path).name
            
            requirements.append(
                f"Test {component.name}:\n"
                f"  File: tests/{test_file_alt}\n"
                f"  Cover: {', '.join(component.key_methods[:3])}\n"
                f"  Types: Unit tests, integration tests"
            )
        
        # Add general requirements
        requirements.append(
            "\nGeneral testing guidelines:\n"
            "  - Happy path test\n"
            "  - Edge case handling\n"
            "  - Error conditions\n"
            "  - Integration with existing components"
        )
        
        return requirements
    
    def _generate_scaffolding(self, task: str, components: List[ArchitecturalComponent]) -> str:
        """Generate boilerplate code for the task"""
        scaffolding = []
        
        scaffolding.append("# Auto-generated scaffolding")
        scaffolding.append(f"# Task: {task}")
        scaffolding.append("")
        
        # Add imports for relevant components
        if components:
            scaffolding.append("# Required imports")
            for component in components[:3]:
                module = component.file_path.replace("/", ".").replace(".py", "")
                scaffolding.append(f"from {module} import {component.name}")
            scaffolding.append("")
        
        # Generate basic class/function structure
        task_lower = task.lower()
        
        if "class" in task_lower or "object" in task_lower:
            # Generate class
            class_name = self._generate_class_name(task)
            scaffolding.append(f"class {class_name}:")
            scaffolding.append(f'    """TODO: Implement {task}"""')
            scaffolding.append("")
            scaffolding.append("    def __init__(self):")
            scaffolding.append("        # TODO: Initialize")
            scaffolding.append("        pass")
            scaffolding.append("")
            scaffolding.append("    def process(self):")
            scaffolding.append("        # TODO: Main logic")
            scaffolding.append("        pass")
        else:
            # Generate function
            func_name = self._generate_function_name(task)
            scaffolding.append(f"def {func_name}():")
            scaffolding.append(f'    """TODO: Implement {task}"""')
            scaffolding.append("    # TODO: Implementation")
            scaffolding.append("    pass")
        
        scaffolding.append("")
        scaffolding.append("# TODO: Add tests")
        
        return "\n".join(scaffolding)
    
    def _generate_class_name(self, task: str) -> str:
        """Generate a class name from task description"""
        words = re.findall(r'\b[A-Z][a-z]+\b|\b[a-z]+\b', task)
        
        if not words:
            return "NewClass"
        
        # Take meaningful words and capitalize
        name_parts = [w.capitalize() for w in words if len(w) > 3][:3]
        
        if not name_parts:
            name_parts = ["New", "Class"]
        
        return "".join(name_parts)
    
    def _generate_function_name(self, task: str) -> str:
        """Generate a function name from task description"""
        words = re.findall(r'\b[a-z]+\b', task.lower())
        
        if not words:
            return "new_function"
        
        # Take meaningful words
        name_parts = [w for w in words if len(w) > 3][:3]
        
        if not name_parts:
            name_parts = ["new", "function"]
        
        return "_".join(name_parts)
    
    def _estimate_time(self, task: str) -> str:
        """Estimate time required for task"""
        task_lower = task.lower()
        
        complexity_indicators = {
            "simple": ["add", "update", "delete", "change"],
            "medium": ["implement", "create", "build", "refactor"],
            "complex": ["design", "architect", "system", "integration"]
        }
        
        for complexity, indicators in complexity_indicators.items():
            if any(ind in task_lower for ind in indicators):
                if complexity == "simple":
                    return "1-2 hours"
                elif complexity == "medium":
                    return "3-6 hours"
                else:
                    return "1-3 days"
        
        return "2-4 hours"  # Default
    
    # ================================================================
    # FORMATTING
    # ================================================================
    
    def format_guide(self, guide: OnboardingGuide) -> str:
        """Format guide as readable text"""
        lines = []
        
        lines.append("=" * 70)
        lines.append(f"ONBOARDING GUIDE: {guide.task_description}")
        lines.append("=" * 70)
        lines.append("")
        
        lines.append("⏱️  ESTIMATED TIME: " + guide.estimated_time)
        lines.append("")
        
        if guide.architectural_context:
            lines.append("🏗️  ARCHITECTURAL CONTEXT:")
            for name, context in guide.architectural_context.items():
                lines.append(f"\n{name}:")
                for line in context.split("\n"):
                    lines.append(f"  {line}")
            lines.append("")
        
        if guide.relevant_patterns:
            lines.append("📐 PATTERNS WE USE:")
            for pattern in guide.relevant_patterns[:5]:
                lines.append(f"\n{pattern}")
            lines.append("")
        
        if guide.code_examples:
            lines.append("💡 RELEVANT EXAMPLES:")
            for example in guide.code_examples[:3]:
                lines.append(f"\n{example}")
            lines.append("")
        
        if guide.common_pitfalls:
            lines.append("⚠️  COMMON PITFALLS:")
            for pitfall in guide.common_pitfalls[:5]:
                lines.append(f"\n{pitfall}")
            lines.append("")
        
        if guide.test_requirements:
            lines.append("🧪 TESTS TO WRITE:")
            for req in guide.test_requirements:
                lines.append(f"\n{req}")
            lines.append("")
        
        if guide.scaffolding_code:
            lines.append("🏗️  SCAFFOLDING CODE:")
            lines.append("")
            lines.append(guide.scaffolding_code)
            lines.append("")
        
        lines.append("=" * 70)
        lines.append("Ready to start? I'll help you every step of the way!")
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
    from project_memory import ProjectMemory
    from temporal_intelligence import TemporalIntelligence
    
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    
    print("🎓 Initializing Expert Assistant...")
    
    memory = ProjectMemory(repo)
    
    try:
        temporal = TemporalIntelligence(repo)
    except ValueError:
        temporal = None
        print("⚠️  Git not available, running without temporal intelligence")
    
    assistant = ExpertAssistant(repo, memory, temporal)
    
    print(f"✅ Mapped {len(assistant.components)} architectural components")
    
    if len(sys.argv) > 2:
        task = " ".join(sys.argv[2:])
        guide = assistant.generate_onboarding_guide(task)
        print("\n" + assistant.format_guide(guide))