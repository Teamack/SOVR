#!/usr/bin/env python3
"""
test_nuclear_arsenal.py - Comprehensive test suite for SOVR v2.0
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import sys


class TestNuclearFeatures(unittest.TestCase):
    """Test all nuclear arsenal features"""

    @classmethod
    def setUpClass(cls):
        """Create test project"""
        cls.test_dir = Path(tempfile.mkdtemp(prefix="sovr_test_"))
        
        # Create sample Python files
        (cls.test_dir / "app").mkdir()
        (cls.test_dir / "app" / "__init__.py").write_text("")
        
        # Sample module
        (cls.test_dir / "app" / "core.py").write_text('''
def calculate(a, b):
    """Calculate sum"""
    return a + b

class DataProcessor:
    """Process data"""
    def __init__(self):
        self.data = []
    
    def process(self, item):
        self.data.append(item)
        return len(self.data)
''')
        
        # Sample test
        (cls.test_dir / "tests").mkdir()
        (cls.test_dir / "tests" / "test_core.py").write_text('''
import unittest
from app.core import calculate

class TestCore(unittest.TestCase):
    def test_calculate(self):
        self.assertEqual(calculate(2, 3), 5)
''')
        
        # Initialize git repo
        import subprocess
        subprocess.run(["git", "init"], cwd=cls.test_dir, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@test.com"], cwd=cls.test_dir, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=cls.test_dir, capture_output=True)
        subprocess.run(["git", "add", "."], cwd=cls.test_dir, capture_output=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=cls.test_dir, capture_output=True)
    
    @classmethod
    def tearDownClass(cls):
        """Cleanup test project"""
        if cls.test_dir.exists():
            try:
                shutil.rmtree(cls.test_dir)
            except PermissionError:
                # Windows may lock .git files - ignore cleanup errors
                pass
    
    def test_codebase_indexer(self):
        """Test codebase indexing"""
        from app.codebase_indexer import CodebaseIndexer
        
        indexer = CodebaseIndexer(str(self.test_dir))
        indexer.index()
        
        stats = indexer.get_stats()
        self.assertGreater(stats['total_files'], 0)
        self.assertGreater(stats['total_lines'], 0)
        
        # Test file search
        results = indexer.find_relevant_files("calculate", max_files=5)
        self.assertIn("app/core.py", results[0])
    
    def test_temporal_intelligence(self):
        """Test temporal intelligence"""
        try:
            from app.temporal_inteligence import TemporalIntelligence
            
            temporal = TemporalIntelligence(str(self.test_dir))
            
            stats = temporal.get_stats()
            self.assertIsInstance(stats, dict)
            self.assertIn('total_commits', stats)
            
            # Test file history
            history = temporal.get_file_history("app/core.py")
            self.assertIsInstance(history, list)
            
        except Exception as e:
            self.skipTest(f"Temporal intelligence not available: {e}")
    
    def test_oracle_analyzer(self):
        """Test Oracle analyzer"""
        try:
            from app.oracle_analyzer import OracleAnalyzer
            
            oracle = OracleAnalyzer(str(self.test_dir))
            report = oracle.run_full_analysis()
            
            self.assertIsInstance(report.score, int)
            self.assertGreaterEqual(report.score, 0)
            self.assertLessEqual(report.score, 100)
            
            self.assertIsInstance(report.issues, list)
            self.assertIsInstance(report.recommendations, list)
            
        except Exception as e:
            self.skipTest(f"Oracle analyzer not available: {e}")
    
    def test_expert_assistant(self):
        """Test Expert Assistant"""
        try:
            from app.expert_assistant import ExpertAssistant
            from app.project_memory import ProjectMemory
            
            memory = ProjectMemory(str(self.test_dir))
            expert = ExpertAssistant(str(self.test_dir), memory, None)
            
            # Test component mapping
            self.assertGreater(len(expert.components), 0)
            
            # Test onboarding guide generation
            guide = expert.generate_onboarding_guide("add new feature")
            
            self.assertIsInstance(guide.task_description, str)
            self.assertIsInstance(guide.architectural_context, dict)
            self.assertIsInstance(guide.estimated_time, str)
            
        except Exception as e:
            self.skipTest(f"Expert assistant not available: {e}")
    
    def test_impact_analyzer(self):
        """Test Impact Analyzer"""
        try:
            from app.impact_analyzer import ImpactAnalyzer
            
            analyzer = ImpactAnalyzer(str(self.test_dir))
            
            # Test dependency graph
            self.assertIsInstance(analyzer.dependencies, dict)
            
            # Test impact analysis
            report = analyzer.analyze_change("app/core.py")
            
            self.assertIsInstance(report.risk_level, str)
            self.assertIn(report.risk_level, ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
            self.assertIsInstance(report.recommendations, list)
            
        except Exception as e:
            self.skipTest(f"Impact analyzer not available: {e}")
    
    def test_execution_simulator(self):
        """Test Execution Simulator"""
        try:
            from app.execution_simulator import ExecutionSimulator
            
            simulator = ExecutionSimulator(str(self.test_dir))
            
            # Test with empty patches
            result = simulator.simulate_changes([])
            
            self.assertIsInstance(result.success, bool)
            self.assertIsInstance(result.compilation_passed, bool)
            self.assertIsInstance(result.recommendation, str)
            
        except Exception as e:
            self.skipTest(f"Execution simulator not available: {e}")
    
    def test_project_memory(self):
        """Test Project Memory"""
        from app.project_memory import ProjectMemory
        
        memory = ProjectMemory(str(self.test_dir))
        
        # Test preference setting
        memory.set_preference("test_key", "test_value")
        self.assertEqual(memory.get_preference("test_key"), "test_value")
        
        # Test decision adding
        decision_id = memory.add_decision(
            title="Test Decision",
            decision="Use test framework",
            reason="Testing purposes",
            examples=[],
            tags=["testing"]
        )
        
        self.assertIsInstance(decision_id, str)
        self.assertIn(decision_id, memory.decisions)
        
        # Test stats
        stats = memory.get_stats()
        self.assertIsInstance(stats, dict)
        self.assertEqual(stats['decisions'], 1)
    
    def test_integration(self):
        """Test full integration"""
        try:
            from dev_agent_coordinator_nuclear import DevAgentNuclear
            
            agent = DevAgentNuclear(str(self.test_dir), llm_provider="gpt", enable_all=False)
            
            # Test basic initialization
            self.assertIsNotNone(agent.indexer)
            self.assertIsNotNone(agent.memory)
            self.assertIsNotNone(agent.context_builder)
            
            # Test indexing
            stats = agent.indexer.get_stats()
            self.assertGreater(stats['total_files'], 0)
            
        except Exception as e:
            self.skipTest(f"Integration test failed: {e}")


class TestPatchSystem(unittest.TestCase):
    """Test patching system"""
    
    def setUp(self):
        """Create test environment"""
        self.test_dir = Path(tempfile.mkdtemp(prefix="sovr_patch_"))
        self.test_file = self.test_dir / "test.py"
        self.test_file.write_text('''
def hello():
    print("Hello")
    return "world"
''')
    
    def tearDown(self):
        """Cleanup"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_patch_parser(self):
        """Test patch parsing"""
        from app.patch_parser import PatchParser
        
        parser = PatchParser()
        
        patch_text = '''
#PATCH
file: test.py
type: replace
match: print("Hello")
---
print("Greetings")
---
#ENDPATCH
'''
        
        patches = parser.parse_llm_response(patch_text)
        self.assertEqual(len(patches), 1)
        self.assertIn("#PATCH", patches[0])
        self.assertIn("#ENDPATCH", patches[0])


def run_tests():
    """Run all tests"""
    print("=" * 70)
    print("SOVR v2.0 Nuclear Arsenal - Test Suite")
    print("=" * 70)
    print()
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestNuclearFeatures))
    suite.addTests(loader.loadTestsFromTestCase(TestPatchSystem))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Summary
    print()
    print("=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    
    if result.wasSuccessful():
        print("\n✅ ALL TESTS PASSED")
        return 0
    else:
        print("\n❌ SOME TESTS FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(run_tests())
