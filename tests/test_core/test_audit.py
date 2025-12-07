"""
Tests for sovr_core.audit module.

Security-critical tests for tamper-evident audit logging.
"""

import pytest
import os
import sys
import json
import tempfile
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from sovr_core.audit import AuditLog


class TestAuditLog:
    """Test AuditLog class."""

    @pytest.fixture
    def audit(self, tmp_path):
        """Create a fresh AuditLog instance."""
        return AuditLog(tmp_path / "audit")

    def test_begin_operation(self, audit):
        """Should create audit ID for operation."""
        audit_id = audit.begin_operation(
            session_id="test-session",
            operation="test_operation",
            params={"key": "value"}
        )

        assert audit_id.startswith("AUDIT-")
        assert len(audit_id) > 10

    def test_complete_operation_success(self, audit):
        """Should log operation completion."""
        audit_id = audit.begin_operation(
            session_id="test-session",
            operation="test_operation",
            params={}
        )

        # Should not raise
        audit.complete_operation(
            audit_id=audit_id,
            success=True,
            result_summary="Operation completed successfully"
        )

    def test_complete_operation_failure(self, audit):
        """Should log operation failure."""
        audit_id = audit.begin_operation(
            session_id="test-session",
            operation="test_operation",
            params={}
        )

        audit.complete_operation(
            audit_id=audit_id,
            success=False,
            error="Something went wrong"
        )

    def test_log_event(self, audit):
        """Should log general events."""
        audit.log_event(
            event_type="USER_ACTION",
            details={"action": "button_click", "target": "submit"},
            severity="INFO"
        )

        # Verify chain is valid
        result = audit.verify_chain()
        assert result["valid"]
        assert result["entries"] >= 1

    def test_verify_chain_empty(self, audit):
        """Empty log should be valid."""
        result = audit.verify_chain()
        assert result["valid"]
        assert result["entries"] == 0

    def test_verify_chain_with_entries(self, audit):
        """Log with entries should be valid."""
        # Add several entries
        for i in range(5):
            audit.log_event(
                event_type=f"TEST_EVENT_{i}",
                details={"index": i},
                severity="INFO"
            )

        result = audit.verify_chain()
        assert result["valid"]
        assert result["entries"] == 5

    def test_hash_chain_integrity(self, audit):
        """Each entry should reference previous hash."""
        # Add entries
        audit.log_event("EVENT_1", {"data": 1})
        audit.log_event("EVENT_2", {"data": 2})
        audit.log_event("EVENT_3", {"data": 3})

        # Read log file
        log_file = audit._get_current_log_file()
        entries = []
        with open(log_file, "r") as f:
            for line in f:
                if line.strip():
                    entries.append(json.loads(line))

        # Verify chain
        for i in range(1, len(entries)):
            assert entries[i]["prev_hash"] == entries[i-1]["hash"]

    def test_entry_hash_computation(self, audit):
        """Entry hash should be computed correctly."""
        audit.log_event("TEST", {"value": 42})

        # Read entry
        log_file = audit._get_current_log_file()
        with open(log_file, "r") as f:
            entry = json.loads(f.readline())

        # Recompute hash
        recomputed = audit._compute_entry_hash(entry)
        assert entry["hash"] == recomputed

    def test_timestamp_format(self, audit):
        """Timestamps should be ISO format UTC."""
        audit.log_event("TEST", {})

        log_file = audit._get_current_log_file()
        with open(log_file, "r") as f:
            entry = json.loads(f.readline())

        timestamp = entry["timestamp"]
        # Should be valid ISO format with UTC indicator
        assert "T" in timestamp
        assert timestamp.endswith("+00:00") or "Z" in timestamp or "+" in timestamp

    def test_multiple_sessions(self, audit):
        """Multiple sessions should be logged correctly."""
        # Session 1
        id1 = audit.begin_operation("session-1", "op1", {})
        audit.complete_operation(id1, True)

        # Session 2
        id2 = audit.begin_operation("session-2", "op2", {})
        audit.complete_operation(id2, False, error="Failed")

        result = audit.verify_chain()
        assert result["valid"]
        assert result["entries"] == 4  # 2 begins + 2 completes


class TestAuditLogTamperDetection:
    """Test tamper detection capabilities."""

    @pytest.fixture
    def audit(self, tmp_path):
        return AuditLog(tmp_path / "audit")

    def test_detect_modified_entry(self, audit):
        """Should detect if an entry is modified."""
        # Create entries
        audit.log_event("EVENT_1", {"original": True})
        audit.log_event("EVENT_2", {"original": True})
        audit.log_event("EVENT_3", {"original": True})

        # Tamper with second entry
        log_file = audit._get_current_log_file()
        with open(log_file, "r") as f:
            lines = f.readlines()

        # Modify the second entry
        entry = json.loads(lines[1])
        entry["details"]["original"] = False  # Tamper!
        lines[1] = json.dumps(entry) + "\n"

        with open(log_file, "w") as f:
            f.writelines(lines)

        # Verify should detect tampering
        result = audit.verify_chain()
        assert not result["valid"]
        assert len(result["errors"]) > 0
        assert "hash mismatch" in result["errors"][0].lower() or "tampering" in result["errors"][0].lower()

    def test_detect_deleted_entry(self, audit):
        """Should detect if an entry is deleted."""
        # Create entries
        audit.log_event("EVENT_1", {})
        audit.log_event("EVENT_2", {})
        audit.log_event("EVENT_3", {})

        # Delete second entry
        log_file = audit._get_current_log_file()
        with open(log_file, "r") as f:
            lines = f.readlines()

        # Remove second line
        del lines[1]

        with open(log_file, "w") as f:
            f.writelines(lines)

        # Verify should detect missing entry (chain break)
        result = audit.verify_chain()
        assert not result["valid"]


class TestAuditLogPersistence:
    """Test audit log persistence."""

    def test_recover_chain_state(self, tmp_path):
        """Should recover chain state from existing log."""
        log_dir = tmp_path / "audit"

        # Create first instance and add entries
        audit1 = AuditLog(log_dir)
        audit1.log_event("EVENT_1", {})
        audit1.log_event("EVENT_2", {})

        last_hash_1 = audit1._last_hash
        count_1 = audit1._entry_count

        # Create second instance (simulates restart)
        audit2 = AuditLog(log_dir)

        # Should recover state
        assert audit2._last_hash == last_hash_1
        assert audit2._entry_count == count_1

        # New entries should chain correctly
        audit2.log_event("EVENT_3", {})

        result = audit2.verify_chain()
        assert result["valid"]
        assert result["entries"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
