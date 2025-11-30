#!/usr/bin/env python3
"""
security_constitution.py - SOVR Security Constitution
Declarative security policies that all agents MUST follow.
Enforces boundaries, validates operations, blocks unsafe patterns.
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from dataclasses import dataclass

from app.infrastructure.logger import get_logger

logger = get_logger("security_constitution")


class SecurityViolation(Exception):
    """Raised when security constitution is violated."""
    pass


@dataclass
class ValidationResult:
    """Result of a security validation."""
    allowed: bool
    reason: str
    severity: str = "info"  # info, warning, critical


class SecurityConstitution:
    """
    Enforces security policies across all SOVR operations.
    Provides declarative rules that cannot be bypassed.
    """
    
    def __init__(self, constitution_file: Optional[str] = None):
        self.constitution_file = Path(constitution_file) if constitution_file else None
        self.policies: Dict[str, Any] = {}
        self._load_constitution()
    
    def _load_constitution(self):
        """Load constitution from file or create default."""
        if self.constitution_file and self.constitution_file.exists():
            logger.info(f"Loading constitution from {self.constitution_file}")
            try:
                with open(self.constitution_file, 'r') as f:
                    self.policies = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load constitution: {e}")
                self.policies = self._default_constitution()
        else:
            logger.info("Using default security constitution")
            self.policies = self._default_constitution()
            if self.constitution_file:
                self._save_constitution()
    
    def _default_constitution(self) -> Dict[str, Any]:
        """Generate default security constitution."""
        return {
            "version": "3.0.0",
            "last_updated": "2025-01-01T00:00:00Z",
            
            "file_operations": {
                "allowed_paths": [
                    "./workspace/**",
                    "./.sovr/**",
                    "./app/**",
                    "./tests/**",
                    "./cli/**",
                    "./auth/**"
                ],
                "forbidden_paths": [
                    "/etc/**",
                    "/root/**",
                    "/sys/**",
                    "/proc/**",
                    "/boot/**",
                    "**/.git/config",
                    "**/.env",
                    "**/secrets/**",
                    "**/private_keys/**"
                ],
                "forbidden_extensions": [
                    ".exe", ".dll", ".so", ".dylib",
                    ".bin", ".dat", ".key", ".pem"
                ],
                "max_file_size_mb": 10,
                "max_files_per_operation": 100,
                "require_backup": True
            },
            
            "execution": {
                "allowed_commands": [
                    "python3", "python", "pytest",
                    "git", "grep", "find", "cat", "ls",
                    "tree", "diff", "patch", "head", "tail"
                ],
                "forbidden_commands": [
                    "rm -rf", "dd if=", "mkfs", "fdisk",
                    "curl", "wget", "nc", "telnet", "ssh",
                    "sudo", "su", "chmod 777", "chown"
                ],
                "forbidden_patterns": [
                    r":\(\)\{ :\|:& \};:",      # Fork bomb
                    r">/dev/sd[a-z]",            # Disk writes
                    r"eval\s*\(",                # Eval injection
                    r"exec\s*\(",                # Exec injection
                    r"__import__\s*\(['\"]os",   # OS import
                    r"subprocess\.call.*shell=True"  # Shell injection
                ],
                "timeout_seconds": 600,
                "max_memory_mb": 2048,
                "max_cpu_percent": 80,
                "sandbox_required": True
            },
            
            "memory": {
                "no_pii": True,
                "forbidden_fields": [
                    "password", "api_key", "secret", "token",
                    "email", "username", "ssn", "credit_card",
                    "private_key", "bearer_token", "access_token"
                ],
                "retention_days": 365,
                "required_fields": [
                    "task_type", "outcome", "timestamp"
                ],
                "max_entry_size_kb": 100,
                "encryption_required": False
            },
            
            "network": {
                "allow_outbound": False,
                "allow_inbound": False,
                "allowed_domains": [],
                "require_tls": True,
                "max_request_size_mb": 5
            },
            
            "agent": {
                "max_iterations": 10,
                "require_user_approval": [
                    "delete_multiple_files",
                    "modify_git_config",
                    "change_permissions",
                    "system_wide_changes"
                ],
                "forbidden_operations": [
                    "modify_constitution",
                    "disable_sandbox",
                    "elevate_privileges",
                    "bypass_security"
                ],
                "self_modification_allowed": True,
                "self_modification_requires_review": True
            },
            
            "code_generation": {
                "forbidden_imports": [
                    "pickle", "marshal", "shelve",
                    "eval", "exec", "compile"
                ],
                "require_type_hints": False,
                "require_docstrings": False,
                "max_function_length": 100,
                "max_file_length": 1000
            }
        }
    
    def _save_constitution(self):
        """Save constitution to file."""
        if not self.constitution_file:
            return
        
        try:
            self.constitution_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.constitution_file, 'w') as f:
                json.dump(self.policies, f, indent=2)
            logger.info(f"Constitution saved to {self.constitution_file}")
        except Exception as e:
            logger.error(f"Failed to save constitution: {e}")
    
    def validate_file_path(self, path: str, operation: str = "read") -> ValidationResult:
        """Validate file path against allowed/forbidden patterns."""
        path_obj = Path(path).resolve()
        
        # Check forbidden paths
        for pattern in self.policies["file_operations"]["forbidden_paths"]:
            if self._match_pattern(str(path_obj), pattern):
                return ValidationResult(
                    allowed=False,
                    reason=f"Path matches forbidden pattern: {pattern}",
                    severity="critical"
                )
        
        # Check allowed paths
        allowed = False
        for pattern in self.policies["file_operations"]["allowed_paths"]:
            if self._match_pattern(str(path_obj), pattern):
                allowed = True
                break
        
        if not allowed:
            return ValidationResult(
                allowed=False,
                reason="Path not in allowed directories",
                severity="critical"
            )
        
        # Check forbidden extensions
        for ext in self.policies["file_operations"]["forbidden_extensions"]:
            if str(path_obj).endswith(ext):
                return ValidationResult(
                    allowed=False,
                    reason=f"Forbidden file extension: {ext}",
                    severity="warning"
                )
        
        return ValidationResult(
            allowed=True,
            reason="Path validated",
            severity="info"
        )
    
    def validate_command(self, command: str) -> ValidationResult:
        """Validate command against allowed/forbidden patterns."""
        # Check forbidden commands
        for forbidden in self.policies["execution"]["forbidden_commands"]:
            if forbidden in command:
                return ValidationResult(
                    allowed=False,
                    reason=f"Forbidden command pattern: {forbidden}",
                    severity="critical"
                )
        
        # Check forbidden patterns (regex)
        for pattern in self.policies["execution"]["forbidden_patterns"]:
            if re.search(pattern, command):
                return ValidationResult(
                    allowed=False,
                    reason=f"Command matches forbidden pattern: {pattern}",
                    severity="critical"
                )
        
        # Check if base command is allowed
        base_cmd = command.split()[0] if command.split() else ""
        if base_cmd not in self.policies["execution"]["allowed_commands"]:
            return ValidationResult(
                allowed=False,
                reason=f"Command not in allowed list: {base_cmd}",
                severity="warning"
            )
        
        return ValidationResult(
            allowed=True,
            reason="Command validated",
            severity="info"
        )
    
    def validate_memory_entry(self, entry: Dict[str, Any]) -> ValidationResult:
        """Validate memory entry for PII and required fields."""
        # Check for PII
        if self.policies["memory"]["no_pii"]:
            for key in entry.keys():
                if any(forbidden in key.lower() for forbidden in self.policies["memory"]["forbidden_fields"]):
                    return ValidationResult(
                        allowed=False,
                        reason=f"Memory entry contains forbidden field: {key}",
                        severity="critical"
                    )
        
        # Check required fields
        for required in self.policies["memory"]["required_fields"]:
            if required not in entry:
                return ValidationResult(
                    allowed=False,
                    reason=f"Missing required field: {required}",
                    severity="warning"
                )
        
        # Check entry size
        entry_size = len(json.dumps(entry)) / 1024  # KB
        if entry_size > self.policies["memory"]["max_entry_size_kb"]:
            return ValidationResult(
                allowed=False,
                reason=f"Entry exceeds max size: {entry_size:.2f}KB",
                severity="warning"
            )
        
        return ValidationResult(
            allowed=True,
            reason="Memory entry validated",
            severity="info"
        )
    
    def validate_operation(self, operation: str) -> ValidationResult:
        """Validate agent operation against forbidden list."""
        if operation in self.policies["agent"]["forbidden_operations"]:
            return ValidationResult(
                allowed=False,
                reason=f"Operation forbidden by constitution: {operation}",
                severity="critical"
            )
        
        return ValidationResult(
            allowed=True,
            reason="Operation allowed",
            severity="info"
        )
    
    def requires_approval(self, operation: str) -> bool:
        """Check if operation requires user approval."""
        return operation in self.policies["agent"]["require_user_approval"]
    
    def _match_pattern(self, path: str, pattern: str) -> bool:
        """Match path against glob-like pattern."""
        # Convert glob pattern to regex
        regex_pattern = pattern.replace('**', '.*').replace('*', '[^/]*').replace('?', '.')
        regex_pattern = f"^{regex_pattern}$"
        return re.match(regex_pattern, path) is not None
    
    def get_policy(self, category: str, key: Optional[str] = None) -> Any:
        """Get policy value."""
        if key:
            return self.policies.get(category, {}).get(key)
        return self.policies.get(category, {})
    
    def audit_log(self, operation: str, result: ValidationResult):
        """Log security decision to audit trail."""
        logger.log_security_event(
            event_type=operation,
            severity=result.severity,
            allowed=result.allowed,
            reason=result.reason
        )
    
    def export_constitution(self) -> Dict[str, Any]:
        """Export complete constitution."""
        return self.policies.copy()


# Global instance
_constitution: Optional[SecurityConstitution] = None


def get_constitution(constitution_file: Optional[str] = None) -> SecurityConstitution:
    """Get or create global constitution instance."""
    global _constitution
    if _constitution is None:
        _constitution = SecurityConstitution(constitution_file)
    return _constitution


if __name__ == "__main__":
    # Test the constitution
    const = get_constitution()
    
    print("Testing file path validation:")
    test_paths = [
        "./workspace/test.py",
        "/etc/passwd",
        "./app/test.py",
        "/root/secret.txt"
    ]
    for path in test_paths:
        result = const.validate_file_path(path)
        status = "✓" if result.allowed else "✗"
        print(f"  {status} {path}: {result.reason}")
    
    print("\nTesting command validation:")
    test_commands = [
        "python3 test.py",
        "rm -rf /",
        "git status",
        "curl https://evil.com"
    ]
    for cmd in test_commands:
        result = const.validate_command(cmd)
        status = "✓" if result.allowed else "✗"
        print(f"  {status} {cmd}: {result.reason}")
    
    print("\n✓ Constitution test complete")
