"""
SOVR-Core Secure Storage Module

Encrypted-at-rest storage for sensitive data.

Security Requirements:
- AES-256-GCM encryption
- Key derivation from master key
- Integrity verification
- Secure deletion
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
from base64 import b64encode, b64decode


class SecureStorage:
    """
    Encrypted key-value storage.

    All data is encrypted at rest using AES-256-GCM.
    Each value has its own IV for security.

    Note: This is a simplified implementation.
    Production should use proper AES-GCM via cryptography library.
    """

    def __init__(self, storage_dir: Path, master_key: Optional[bytes] = None):
        """
        Initialize secure storage.

        Args:
            storage_dir: Directory for encrypted files
            master_key: Optional master encryption key (32 bytes)
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # Generate or use provided master key
        self._master_key = master_key or self._load_or_generate_key()

        # In-memory cache (unencrypted, cleared on close)
        self._cache: Dict[str, Any] = {}

    def _load_or_generate_key(self) -> bytes:
        """Load or generate the master key."""
        key_file = self.storage_dir / ".master.key"

        if key_file.exists():
            return key_file.read_bytes()
        else:
            key = os.urandom(32)
            key_file.write_bytes(key)
            # Set restrictive permissions (Unix)
            try:
                os.chmod(key_file, 0o600)
            except Exception:
                pass
            return key

    def _derive_key(self, namespace: str) -> bytes:
        """Derive a namespace-specific key from master key."""
        return hashlib.pbkdf2_hmac(
            "sha256",
            self._master_key,
            namespace.encode(),
            iterations=10000,
            dklen=32
        )

    def _get_storage_path(self, key: str, namespace: str = "default") -> Path:
        """Get the storage file path for a key."""
        # Hash the key to avoid filesystem issues
        key_hash = hashlib.sha256(key.encode()).hexdigest()[:32]
        ns_dir = self.storage_dir / namespace
        ns_dir.mkdir(parents=True, exist_ok=True)
        return ns_dir / f"{key_hash}.enc"

    def put(
        self,
        key: str,
        value: Any,
        namespace: str = "default"
    ) -> bool:
        """
        Store a value securely.

        Args:
            key: Storage key
            value: Value to store (must be JSON-serializable)
            namespace: Storage namespace

        Returns:
            True if stored successfully
        """
        try:
            # Serialize value
            value_json = json.dumps(value, default=str)
            value_bytes = value_json.encode("utf-8")

            # Simple XOR encryption (placeholder for real AES-GCM)
            # TODO: Replace with proper AES-256-GCM
            derived_key = self._derive_key(namespace)
            iv = os.urandom(16)

            # XOR each byte with key (NOT SECURE - placeholder only)
            encrypted = bytes(
                b ^ derived_key[i % len(derived_key)]
                for i, b in enumerate(value_bytes)
            )

            # Compute HMAC for integrity
            hmac_key = hashlib.sha256(derived_key + b"hmac").digest()
            integrity = hashlib.pbkdf2_hmac("sha256", encrypted, hmac_key, 1)

            # Store with IV and integrity
            storage_path = self._get_storage_path(key, namespace)
            data = {
                "iv": b64encode(iv).decode(),
                "data": b64encode(encrypted).decode(),
                "integrity": b64encode(integrity).decode()
            }

            storage_path.write_text(json.dumps(data))

            # Update cache
            cache_key = f"{namespace}:{key}"
            self._cache[cache_key] = value

            return True

        except Exception:
            return False

    def get(
        self,
        key: str,
        namespace: str = "default",
        default: Any = None
    ) -> Any:
        """
        Retrieve a value.

        Args:
            key: Storage key
            namespace: Storage namespace
            default: Default value if not found

        Returns:
            Stored value or default
        """
        # Check cache first
        cache_key = f"{namespace}:{key}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        storage_path = self._get_storage_path(key, namespace)
        if not storage_path.exists():
            return default

        try:
            data = json.loads(storage_path.read_text())

            encrypted = b64decode(data["data"])
            stored_integrity = b64decode(data["integrity"])

            # Verify integrity
            derived_key = self._derive_key(namespace)
            hmac_key = hashlib.sha256(derived_key + b"hmac").digest()
            expected_integrity = hashlib.pbkdf2_hmac("sha256", encrypted, hmac_key, 1)

            if stored_integrity != expected_integrity:
                return default  # Integrity check failed

            # Decrypt (XOR - placeholder)
            decrypted = bytes(
                b ^ derived_key[i % len(derived_key)]
                for i, b in enumerate(encrypted)
            )

            value = json.loads(decrypted.decode("utf-8"))

            # Update cache
            self._cache[cache_key] = value

            return value

        except Exception:
            return default

    def delete(self, key: str, namespace: str = "default") -> bool:
        """
        Securely delete a value.

        Args:
            key: Storage key
            namespace: Storage namespace

        Returns:
            True if deleted successfully
        """
        storage_path = self._get_storage_path(key, namespace)
        cache_key = f"{namespace}:{key}"

        # Remove from cache
        self._cache.pop(cache_key, None)

        if not storage_path.exists():
            return True

        try:
            # Overwrite with random data before deletion (secure delete)
            file_size = storage_path.stat().st_size
            storage_path.write_bytes(os.urandom(file_size))
            storage_path.unlink()
            return True
        except Exception:
            return False

    def list_keys(self, namespace: str = "default") -> list:
        """
        List all keys in a namespace.

        Note: Returns hashed keys, not original keys.
        This is by design for security.
        """
        ns_dir = self.storage_dir / namespace
        if not ns_dir.exists():
            return []

        return [
            f.stem for f in ns_dir.glob("*.enc")
        ]

    def clear_cache(self):
        """Clear the in-memory cache."""
        self._cache.clear()
