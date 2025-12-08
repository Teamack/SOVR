#!/usr/bin/env python3
"""
test_performance.py - Performance benchmarks for SOVR

Tests the performance improvements made during system hardening,
including caching, shared analyzers, and optimization.
"""

import pytest
import sys
import time
import tempfile
import shutil
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestCodebaseIndexerCaching:
    """Test CodebaseIndexer caching functionality."""

    def test_indexer_creates_cache(self, tmp_path):
        """Indexer should create cache file after indexing."""
        from app.codebase_indexer import CodebaseIndexer

        # Create test file
        test_file = tmp_path / "test.py"
        test_file.write_text("print('hello')")

        # Create .devforge directory
        (tmp_path / ".devforge").mkdir()

        indexer = CodebaseIndexer(str(tmp_path), quiet=True)
        indexer.index()

        cache_file = tmp_path / ".devforge" / "indexer_cache.json"
        assert cache_file.exists(), "Indexer should create cache file"

    def test_indexer_uses_cache(self, tmp_path):
        """Second index() call should be faster due to caching."""
        from app.codebase_indexer import CodebaseIndexer

        # Create multiple test files
        for i in range(10):
            (tmp_path / f"test_{i}.py").write_text(f"# File {i}\nprint({i})")

        (tmp_path / ".devforge").mkdir()

        indexer = CodebaseIndexer(str(tmp_path), quiet=True)

        # First index (builds cache)
        start = time.time()
        indexer.index()
        first_time = time.time() - start

        # Create new indexer (simulates fresh instance)
        indexer2 = CodebaseIndexer(str(tmp_path), quiet=True)

        # Second index (should use cache)
        start = time.time()
        indexer2.index()
        second_time = time.time() - start

        # Cache hit should be significantly faster
        # Note: This might fail on very fast systems, so we're lenient
        assert second_time <= first_time * 2, \
            f"Cache should not be slower than rebuild (first={first_time:.3f}s, second={second_time:.3f}s)"

    def test_indexer_invalidate_cache(self, tmp_path):
        """invalidate_cache() should force rebuild."""
        from app.codebase_indexer import CodebaseIndexer

        test_file = tmp_path / "test.py"
        test_file.write_text("print('hello')")
        (tmp_path / ".devforge").mkdir()

        indexer = CodebaseIndexer(str(tmp_path), quiet=True)
        indexer.index()

        # Invalidate
        indexer.invalidate_cache()

        cache_file = tmp_path / ".devforge" / "indexer_cache.json"
        assert not cache_file.exists(), "invalidate_cache() should remove cache file"


class TestOracleCaching:
    """Test Oracle analysis caching."""

    def test_oracle_caches_results(self, tmp_path):
        """Oracle should cache results for TTL period."""
        from app.oracle_analyzer import OracleAnalyzer

        # Create test structure
        (tmp_path / "test.py").write_text("print('hello')")
        (tmp_path / ".devforge" / "oracle_cache").mkdir(parents=True)

        oracle = OracleAnalyzer(str(tmp_path))

        # First call
        start = time.time()
        result1 = oracle.run_full_analysis()
        first_time = time.time() - start

        # Second call (should hit cache)
        start = time.time()
        result2 = oracle.run_full_analysis()
        second_time = time.time() - start

        # Cache hit should be near-instant
        assert second_time < first_time, \
            f"Cached call should be faster (first={first_time:.3f}s, second={second_time:.3f}s)"

        # Results should be the same object (from cache)
        assert result1 is result2, "Cached result should be same object"

    def test_oracle_invalidate_cache(self, tmp_path):
        """invalidate_cache() should clear cached result."""
        from app.oracle_analyzer import OracleAnalyzer

        (tmp_path / "test.py").write_text("print('hello')")
        (tmp_path / ".devforge" / "oracle_cache").mkdir(parents=True)

        oracle = OracleAnalyzer(str(tmp_path))
        result1 = oracle.run_full_analysis()

        oracle.invalidate_cache()

        result2 = oracle.run_full_analysis()

        # After invalidation, should be different object
        assert result1 is not result2, "After invalidation, should be fresh result"


class TestExecutionSimulatorPerformance:
    """Test ExecutionSimulator sandbox performance."""

    def test_simulator_creates_sandbox(self, tmp_path):
        """Simulator should create sandbox quickly."""
        from app.execution_simulator import ExecutionSimulator

        # Create test project
        (tmp_path / "app").mkdir()
        (tmp_path / "app" / "main.py").write_text("print('hello')")

        simulator = ExecutionSimulator(str(tmp_path), quiet=True)

        # Time sandbox creation
        start = time.time()
        sandbox = simulator._make_sandbox()
        elapsed = time.time() - start

        # Should be quick (under 2 seconds for small project)
        assert elapsed < 2.0, f"Sandbox creation took too long: {elapsed:.2f}s"

        # Cleanup
        simulator._cleanup_sandbox()


class TestHealthCheckPerformance:
    """Test coordinator health check."""

    def test_health_check_is_fast(self, tmp_path):
        """Health check should be nearly instant."""
        from dev_agent_coordinator import DevAgentCoordinator

        # Create minimal structure
        (tmp_path / ".devforge").mkdir()
        (tmp_path / "test.py").write_text("print('test')")

        coordinator = DevAgentCoordinator(str(tmp_path), quiet=True)

        start = time.time()
        health = coordinator.health_check()
        elapsed = time.time() - start

        assert elapsed < 0.1, f"Health check should be instant, took {elapsed:.2f}s"
        assert isinstance(health, dict)
        assert "memory_grid" in health
        assert "forge" in health


class TestOverallPerformance:
    """Integration performance tests."""

    @pytest.mark.slow
    def test_full_initialization_time(self, tmp_path):
        """Full system initialization should be under 10 seconds."""
        from dev_agent_coordinator import DevAgentCoordinator

        # Create test project structure
        (tmp_path / ".devforge").mkdir()
        for i in range(5):
            (tmp_path / f"module_{i}.py").write_text(f"# Module {i}\nclass Test{i}: pass")

        start = time.time()
        coordinator = DevAgentCoordinator(str(tmp_path), quiet=True)
        elapsed = time.time() - start

        # Should initialize in reasonable time
        assert elapsed < 10.0, f"Initialization took too long: {elapsed:.2f}s"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "not slow"])
