"""
SOVR-Core Secure Storage Module

Encrypted-at-rest storage for sensitive data.

Security Requirements:
- AES-256-GCM encryption (NIST approved)
- Key derivation from master key via PBKDF2
- Authenticated encryption (integrity + confidentiality)
- Secure deletion with overwrite
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
from base64 import b64encode, b64decode

# Use cryptography library for proper AES-256-GCM
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.backends import default_backend
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False


class SecureStorage:
    """
    Encrypted key-value storage with AES-256-GCM.

    All data is encrypted at rest using authenticated encryption.
    Each value has its own nonce (IV) for security.

    Security Properties:
    - Confidentiality: AES-256-GCM encryption
    - Integrity: GCM authentication tag
    - Key Isolation: Namespace-specific derived keys
    - Secure Deletion: Overwrite before unlink
    """

    # Nonce size for AES-GCM (96 bits recommended by NIST)
    NONCE_SIZE = 12

    # Key derivation iterations (NIST 2023 recommends 600,000 for PBKDF2-SHA256)
    KDF_ITERATIONS = 100000  # Balance security and performance

    def __init__(self, storage_dir: Path, master_key: Optional[bytes] = None):
        """
        Initialize secure storage.

        Args:
            storage_dir: Directory for encrypted files
            master_key: Optional master encryption key (32 bytes)
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        # Check crypto availability
        if not CRYPTO_AVAILABLE:
            raise RuntimeError(
                "cryptography library required for secure storage. "
                "Install with: pip install cryptography"
            )

        # Generate or use provided master key
        self._master_key = master_key or self._load_or_generate_key()

        # In-memory cache (unencrypted, cleared on close)
        self._cache: Dict[str, Any] = {}

        # Key cache to avoid repeated derivation
        self._key_cache: Dict[str, bytes] = {}

    def _load_or_generate_key(self) -> bytes:
        """Load or generate the master key."""
        key_file = self.storage_dir / ".master.key"

        if key_file.exists():
            key = key_file.read_bytes()
            if len(key) != 32:
                raise ValueError("Master key must be 32 bytes")
            return key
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
        """
        Derive a namespace-specific key from master key using PBKDF2.

        This ensures different namespaces use different encryption keys,
        providing cryptographic isolation.
        """
        if namespace in self._key_cache:
            return self._key_cache[namespace]

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=namespace.encode("utf-8"),
            iterations=self.KDF_ITERATIONS,
            backend=default_backend()
        )

        derived_key = kdf.derive(self._master_key)
        self._key_cache[namespace] = derived_key
        return derived_key

    def _get_storage_path(self, key: str, namespace: str = "default") -> Path:
        """Get the storage file path for a key."""
        # Hash the key to avoid filesystem issues and hide key names
        key_hash = hashlib.sha256(key.encode()).hexdigest()[:32]
        ns_dir = self.storage_dir / namespace
        ns_dir.mkdir(parents=True, exist_ok=True)
        return ns_dir / f"{key_hash}.enc"

    def _encrypt(self, plaintext: bytes, key: bytes) -> tuple:
        """
        Encrypt data using AES-256-GCM.

        Args:
            plaintext: Data to encrypt
            key: 32-byte encryption key

        Returns:
            Tuple of (nonce, ciphertext) where ciphertext includes auth tag
        """
        nonce = os.urandom(self.NONCE_SIZE)
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)
        return nonce, ciphertext

    def _decrypt(self, nonce: bytes, ciphertext: bytes, key: bytes) -> bytes:
        """
        Decrypt data using AES-256-GCM.

        Args:
            nonce: 12-byte nonce used for encryption
            ciphertext: Encrypted data with auth tag
            key: 32-byte encryption key

        Returns:
            Decrypted plaintext

        Raises:
            cryptography.exceptions.InvalidTag: If authentication fails
        """
        aesgcm = AESGCM(key)
        return aesgcm.decrypt(nonce, ciphertext, None)

    def put(
        self,
        key: str,
        value: Any,
        namespace: str = "default"
    ) -> bool:
        """
        Store a value securely with AES-256-GCM encryption.

        Args:
            key: Storage key
            value: Value to store (must be JSON-serializable)
            namespace: Storage namespace for key isolation

        Returns:
            True if stored successfully
        """
        try:
            # Serialize value to JSON
            value_json = json.dumps(value, default=str)
            value_bytes = value_json.encode("utf-8")

            # Derive namespace-specific key
            derived_key = self._derive_key(namespace)

            # Encrypt with AES-256-GCM
            nonce, ciphertext = self._encrypt(value_bytes, derived_key)

            # Store nonce + ciphertext
            storage_path = self._get_storage_path(key, namespace)
            data = {
                "v": 2,  # Version 2 = AES-GCM
                "n": b64encode(nonce).decode("ascii"),
                "c": b64encode(ciphertext).decode("ascii"),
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
        Retrieve and decrypt a value.

        Args:
            key: Storage key
            namespace: Storage namespace
            default: Default value if not found or decryption fails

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

            # Check version
            version = data.get("v", 1)

            if version == 2:
                # AES-GCM encrypted
                nonce = b64decode(data["n"])
                ciphertext = b64decode(data["c"])

                # Derive key and decrypt
                derived_key = self._derive_key(namespace)
                plaintext = self._decrypt(nonce, ciphertext, derived_key)

                value = json.loads(plaintext.decode("utf-8"))

            elif version == 1:
                # Legacy XOR format - migrate on read
                encrypted = b64decode(data["data"])
                derived_key = self._derive_key(namespace)

                # Decrypt legacy XOR
                decrypted = bytes(
                    b ^ derived_key[i % len(derived_key)]
                    for i, b in enumerate(encrypted)
                )

                value = json.loads(decrypted.decode("utf-8"))

                # Re-encrypt with AES-GCM (migration)
                self.put(key, value, namespace)

            else:
                return default

            # Update cache
            self._cache[cache_key] = value
            return value

        except Exception:
            return default

    def delete(self, key: str, namespace: str = "default") -> bool:
        """
        Securely delete a value.

        Overwrites the file with random data before deletion
        to prevent data recovery.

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
            # Secure delete: overwrite with random data 3 times
            file_size = storage_path.stat().st_size
            for _ in range(3):
                storage_path.write_bytes(os.urandom(file_size))

            # Then delete
            storage_path.unlink()
            return True
        except Exception:
            return False

    def exists(self, key: str, namespace: str = "default") -> bool:
        """Check if a key exists."""
        cache_key = f"{namespace}:{key}"
        if cache_key in self._cache:
            return True
        return self._get_storage_path(key, namespace).exists()

    def list_keys(self, namespace: str = "default") -> list:
        """
        List all keys in a namespace.

        Note: Returns hashed keys, not original keys.
        This is by design for security.
        """
        ns_dir = self.storage_dir / namespace
        if not ns_dir.exists():
            return []

        return [f.stem for f in ns_dir.glob("*.enc")]

    def clear_cache(self):
        """Clear the in-memory cache."""
        self._cache.clear()

    def clear_namespace(self, namespace: str = "default") -> int:
        """
        Securely delete all keys in a namespace.

        Returns:
            Number of keys deleted
        """
        ns_dir = self.storage_dir / namespace
        if not ns_dir.exists():
            return 0

        count = 0
        for key_file in ns_dir.glob("*.enc"):
            try:
                # Secure overwrite
                file_size = key_file.stat().st_size
                for _ in range(3):
                    key_file.write_bytes(os.urandom(file_size))
                key_file.unlink()
                count += 1
            except Exception:
                pass

        # Clear cache entries for this namespace
        keys_to_remove = [k for k in self._cache if k.startswith(f"{namespace}:")]
        for k in keys_to_remove:
            del self._cache[k]

        return count

    def rotate_master_key(self, new_key: bytes) -> bool:
        """
        Rotate the master key by re-encrypting all data.

        Args:
            new_key: New 32-byte master key

        Returns:
            True if rotation successful
        """
        if len(new_key) != 32:
            raise ValueError("Master key must be 32 bytes")

        # Save old key for potential rollback
        old_key = self._master_key
        old_key_cache = self._key_cache.copy()

        try:
            # Collect all encrypted data (decrypt with old key)
            all_data = {}
            for ns_dir in self.storage_dir.iterdir():
                if ns_dir.is_dir() and not ns_dir.name.startswith("."):
                    namespace = ns_dir.name
                    for key_file in ns_dir.glob("*.enc"):
                        try:
                            # Read and decrypt with old key
                            data = json.loads(key_file.read_text())
                            if data.get("v") == 2:
                                nonce = b64decode(data["n"])
                                ciphertext = b64decode(data["c"])
                                derived_key = self._derive_key(namespace)
                                plaintext = self._decrypt(nonce, ciphertext, derived_key)
                                all_data[(namespace, key_file.stem)] = plaintext
                        except Exception:
                            # Skip files that can't be decrypted (corrupted/tampered)
                            pass

            # Update master key
            self._master_key = new_key
            self._key_cache.clear()

            # Re-encrypt all data with new key
            for (namespace, key_hash), plaintext in all_data.items():
                derived_key = self._derive_key(namespace)
                nonce, ciphertext = self._encrypt(plaintext, derived_key)

                storage_path = self.storage_dir / namespace / f"{key_hash}.enc"
                data = {
                    "v": 2,
                    "n": b64encode(nonce).decode("ascii"),
                    "c": b64encode(ciphertext).decode("ascii"),
                }
                storage_path.write_text(json.dumps(data))

            # Update key file
            key_file_path = self.storage_dir / ".master.key"
            key_file_path.write_bytes(new_key)

            return True

        except Exception:
            # Rollback on failure
            self._master_key = old_key
            self._key_cache = old_key_cache
            return False
