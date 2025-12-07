"""
SOVR-Core Audit Module

Tamper-evident audit logging system.

Security Requirements:
- Append-only log files
- Hash-chained entries (blockchain-style)
- Cryptographic signatures
- Tamper detection
- Secure timestamps
"""

import os
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import threading


class AuditLog:
    """
    Tamper-evident audit logging system.

    Each log entry contains:
    - Unique ID
    - Timestamp (UTC)
    - Previous entry hash (chain)
    - Operation details
    - SHA-256 hash of entry

    The hash chain ensures any tampering is detectable.
    """

    def __init__(self, log_dir: Path):
        """
        Initialize audit log.

        Args:
            log_dir: Directory for audit log files
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self._lock = threading.Lock()
        self._entry_count = 0
        self._last_hash = self._get_genesis_hash()

        # Load last hash from existing log
        self._recover_chain_state()

    def _get_genesis_hash(self) -> str:
        """Get the genesis (first) hash for the chain."""
        genesis = "SOVR-AUDIT-GENESIS-v1"
        return hashlib.sha256(genesis.encode()).hexdigest()

    def _recover_chain_state(self):
        """Recover chain state from existing log files."""
        log_file = self._get_current_log_file()
        if log_file.exists():
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            entry = json.loads(line)
                            self._last_hash = entry.get("hash", self._last_hash)
                            self._entry_count += 1
            except Exception:
                pass  # Start fresh if recovery fails

    def _get_current_log_file(self) -> Path:
        """Get log file for current month."""
        now = datetime.now(timezone.utc)
        filename = f"audit_{now.year}_{now.month:02d}.jsonl"
        return self.log_dir / filename

    def _compute_entry_hash(self, entry: Dict[str, Any]) -> str:
        """Compute SHA-256 hash of entry (excluding the hash field)."""
        entry_copy = {k: v for k, v in entry.items() if k != "hash"}
        entry_json = json.dumps(entry_copy, sort_keys=True, default=str)
        return hashlib.sha256(entry_json.encode()).hexdigest()

    def begin_operation(
        self,
        session_id: str,
        operation: str,
        params: Dict[str, Any]
    ) -> str:
        """
        Log the start of an operation.

        Args:
            session_id: Session identifier
            operation: Operation name
            params: Operation parameters (sanitized)

        Returns:
            Unique audit ID for this operation
        """
        with self._lock:
            self._entry_count += 1

            entry = {
                "id": f"AUDIT-{self._entry_count:08d}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "session_id": session_id,
                "event": "OPERATION_START",
                "operation": operation,
                "params": params,
                "prev_hash": self._last_hash
            }

            entry["hash"] = self._compute_entry_hash(entry)
            self._last_hash = entry["hash"]

            self._write_entry(entry)

            return entry["id"]

    def complete_operation(
        self,
        audit_id: str,
        success: bool,
        result_summary: str = "",
        error: str = ""
    ):
        """
        Log the completion of an operation.

        Args:
            audit_id: Audit ID from begin_operation
            success: Whether operation succeeded
            result_summary: Brief result description
            error: Error message if failed
        """
        with self._lock:
            self._entry_count += 1

            entry = {
                "id": f"AUDIT-{self._entry_count:08d}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": "OPERATION_COMPLETE",
                "ref_id": audit_id,
                "success": success,
                "result_summary": result_summary[:500] if result_summary else "",
                "error": error[:500] if error else "",
                "prev_hash": self._last_hash
            }

            entry["hash"] = self._compute_entry_hash(entry)
            self._last_hash = entry["hash"]

            self._write_entry(entry)

    def log_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        severity: str = "INFO"
    ):
        """
        Log a general event.

        Args:
            event_type: Event type identifier
            details: Event details
            severity: INFO, WARNING, ERROR, CRITICAL
        """
        with self._lock:
            self._entry_count += 1

            entry = {
                "id": f"AUDIT-{self._entry_count:08d}",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event": event_type,
                "severity": severity,
                "details": details,
                "prev_hash": self._last_hash
            }

            entry["hash"] = self._compute_entry_hash(entry)
            self._last_hash = entry["hash"]

            self._write_entry(entry)

    def _write_entry(self, entry: Dict[str, Any]):
        """Write entry to log file."""
        log_file = self._get_current_log_file()
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")

    def verify_chain(self) -> Dict[str, Any]:
        """
        Verify integrity of the audit chain.

        Returns:
            Dict with 'valid' boolean and details
        """
        log_file = self._get_current_log_file()
        if not log_file.exists():
            return {"valid": True, "entries": 0, "message": "No log file exists"}

        prev_hash = self._get_genesis_hash()
        entry_count = 0
        errors = []

        with open(log_file, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                if not line.strip():
                    continue

                try:
                    entry = json.loads(line)
                    entry_count += 1

                    # Verify previous hash link
                    if entry.get("prev_hash") != prev_hash:
                        errors.append(f"Line {line_num}: Chain break - previous hash mismatch")

                    # Verify entry hash
                    stored_hash = entry.get("hash")
                    computed_hash = self._compute_entry_hash(entry)

                    if stored_hash != computed_hash:
                        errors.append(f"Line {line_num}: Entry hash mismatch (tampering detected)")

                    prev_hash = stored_hash

                except json.JSONDecodeError:
                    errors.append(f"Line {line_num}: Invalid JSON")

        return {
            "valid": len(errors) == 0,
            "entries": entry_count,
            "errors": errors
        }
