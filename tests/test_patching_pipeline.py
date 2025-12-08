#!/usr/bin/env python3
"""
test_patching_pipeline.py - Unit tests for SOVR patching pipeline

Tests the complete patch flow from ForgeAgent through to application,
validating all the fixes made during the system hardening.
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.patch_parser import PatchParser, PatchSet
from app.execution_simulator import SimulationResult


class TestPatchSet:
    """Test PatchSet validation logic."""

    def test_patchset_is_valid_with_files(self):
        """PatchSet with files and no errors should be valid."""
        ps = PatchSet(
            files={"test.py": "content"},
            errors=[]
        )
        assert ps.is_valid() is True

    def test_patchset_invalid_with_errors(self):
        """PatchSet with errors should be invalid."""
        ps = PatchSet(
            files={"test.py": "content"},
            errors=["Some error"]
        )
        assert ps.is_valid() is False

    def test_patchset_invalid_when_empty(self):
        """PatchSet with no files should be invalid."""
        ps = PatchSet(
            files={},
            errors=[]
        )
        assert ps.is_valid() is False

    def test_patchset_as_dict(self):
        """as_dict() should return the files dict."""
        files = {"app/test.py": "print('hello')"}
        ps = PatchSet(files=files, errors=[])
        assert ps.as_dict() == files


class TestPatchParser:
    """Test PatchParser extraction."""

    def test_parse_single_patch_block(self):
        """Parser should extract single #PATCH block."""
        parser = PatchParser()
        text = """#PATCH file=app/test.py
print("hello world")
"""
        result = parser.parse_patch_text(text)
        assert result is not None
        assert "app/test.py" in result.files
        assert "hello world" in result.files["app/test.py"]

    def test_parse_multiple_patch_blocks(self):
        """Parser should extract multiple #PATCH blocks."""
        parser = PatchParser()
        text = """#PATCH file=app/file1.py
content1

#PATCH file=app/file2.py
content2
"""
        result = parser.parse_patch_text(text)
        assert result is not None
        assert len(result.files) == 2
        assert "app/file1.py" in result.files
        assert "app/file2.py" in result.files

    def test_parse_rejects_path_traversal(self):
        """Parser should reject paths with traversal."""
        parser = PatchParser()
        text = """#PATCH file=../../../etc/passwd
malicious content
"""
        result = parser.parse_patch_text(text)
        # Should either be empty or have errors
        assert result is None or not result.is_valid()


class TestSimulationResult:
    """Test SimulationResult dataclass."""

    def test_simulation_result_has_applied_patches(self):
        """SimulationResult should include applied_patches field."""
        patches = {"test.py": "content"}
        result = SimulationResult(
            success=True,
            errors=[],
            warnings=[],
            test_output="Tests passed",
            applied_patches=patches
        )
        assert result.applied_patches == patches

    def test_simulation_result_default_patches(self):
        """SimulationResult should default applied_patches to empty dict."""
        result = SimulationResult(
            success=True,
            errors=[],
            warnings=[],
            test_output=""
        )
        assert result.applied_patches == {}


class TestForgeAgentReturns:
    """Test ForgeAgent return value structure."""

    def test_forge_agent_import(self):
        """ForgeAgent should be importable."""
        from app.forge_agent import ForgeAgent
        assert ForgeAgent is not None

    @patch('app.forge_agent.LLMSession')
    @patch('app.forge_agent.CodebaseIndexer')
    def test_forge_agent_returns_patches_key(self, mock_indexer, mock_llm):
        """ForgeAgent.run_task() should return 'patches' key."""
        # Setup mocks
        mock_indexer_instance = MagicMock()
        mock_indexer.return_value = mock_indexer_instance

        mock_llm_instance = MagicMock()
        mock_llm_instance.complete.return_value = """#PATCH file=test.py
print("test")
"""
        mock_llm.return_value = mock_llm_instance

        # Mock the simulator to return success
        from app.forge_agent import ForgeAgent

        with patch.object(ForgeAgent, '_apply_patch_set', return_value=True):
            with patch('app.forge_agent.ExecutionSimulator') as mock_sim:
                mock_sim_instance = MagicMock()
                mock_sim_instance.simulate_patch.return_value = SimulationResult(
                    success=True,
                    errors=[],
                    warnings=[],
                    test_output="OK",
                    applied_patches={"test.py": 'print("test")'}
                )
                mock_sim.return_value = mock_sim_instance

                agent = ForgeAgent(project_root=".", quiet=True)
                result = agent.run_task("Test task")

                # Verify patches key exists in result
                assert "patches" in result, "ForgeAgent must return 'patches' key"


class TestCoordinatorIntegration:
    """Test coordinator receives patches from ForgeAgent."""

    def test_coordinator_health_check(self):
        """Coordinator should have health_check method."""
        from dev_agent_coordinator import DevAgentCoordinator

        # Just verify the method exists and returns expected structure
        assert hasattr(DevAgentCoordinator, 'health_check')


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
