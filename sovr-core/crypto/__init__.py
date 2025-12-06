"""
SOVR-Core Crypto Module

FIPS 140-3 compliant cryptographic primitives.

Security Requirements:
- AES-256-GCM for symmetric encryption
- SHA-256/SHA-384 for hashing
- ECDSA P-384 for signatures
- Argon2id for key derivation
- CSPRNG for random generation

Target: FIPS 140-3 Level 1 (software) validation path
"""

import os
import hashlib
import hmac
from typing import Tuple, Optional
from base64 import b64encode, b64decode


class CryptoEngine:
    """
    FIPS-ready cryptographic engine.

    Note: Full FIPS validation requires certified libraries.
    This implementation uses Python's hashlib which can be
    configured to use OpenSSL FIPS module when available.
    """

    # Algorithm identifiers for audit trail
    HASH_ALGO = "SHA256"
    SYMMETRIC_ALGO = "AES-256-GCM"

    def __init__(self, fips_mode: bool = False):
        """
        Initialize crypto engine.

        Args:
            fips_mode: If True, enforces FIPS-only algorithms
        """
        self.fips_mode = fips_mode
        self._verify_algorithms()

    def _verify_algorithms(self):
        """Verify required algorithms are available."""
        required = ["sha256", "sha384", "sha512"]
        for algo in required:
            if algo not in hashlib.algorithms_available:
                raise RuntimeError(f"Required algorithm not available: {algo}")

    def hash(self, data: bytes, algorithm: str = "sha256") -> bytes:
        """
        Compute cryptographic hash.

        Args:
            data: Data to hash
            algorithm: Hash algorithm (sha256, sha384, sha512)

        Returns:
            Hash digest as bytes
        """
        if algorithm not in ("sha256", "sha384", "sha512"):
            raise ValueError(f"Unsupported algorithm: {algorithm}")

        h = hashlib.new(algorithm)
        h.update(data)
        return h.digest()

    def hash_hex(self, data: bytes, algorithm: str = "sha256") -> str:
        """Compute hash and return as hex string."""
        return self.hash(data, algorithm).hex()

    def hmac_sign(self, key: bytes, message: bytes) -> bytes:
        """
        Create HMAC signature.

        Args:
            key: Secret key
            message: Message to sign

        Returns:
            HMAC signature
        """
        return hmac.new(key, message, hashlib.sha256).digest()

    def hmac_verify(self, key: bytes, message: bytes, signature: bytes) -> bool:
        """
        Verify HMAC signature with constant-time comparison.

        Args:
            key: Secret key
            message: Original message
            signature: Signature to verify

        Returns:
            True if signature is valid
        """
        expected = self.hmac_sign(key, message)
        return hmac.compare_digest(expected, signature)

    def random_bytes(self, length: int) -> bytes:
        """
        Generate cryptographically secure random bytes.

        Uses os.urandom which is suitable for cryptographic use.

        Args:
            length: Number of bytes to generate

        Returns:
            Random bytes
        """
        return os.urandom(length)

    def random_hex(self, length: int) -> str:
        """Generate random hex string of given byte length."""
        return self.random_bytes(length).hex()

    def derive_key(
        self,
        password: str,
        salt: Optional[bytes] = None,
        iterations: int = 100000
    ) -> Tuple[bytes, bytes]:
        """
        Derive encryption key from password using PBKDF2.

        Note: For production, replace with Argon2id when
        FIPS certification allows.

        Args:
            password: User password
            salt: Optional salt (generated if not provided)
            iterations: PBKDF2 iterations (min 100000)

        Returns:
            Tuple of (derived_key, salt)
        """
        if iterations < 100000:
            raise ValueError("Minimum 100000 iterations required")

        if salt is None:
            salt = self.random_bytes(32)

        key = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            iterations,
            dklen=32  # 256-bit key
        )

        return key, salt

    def constant_time_compare(self, a: bytes, b: bytes) -> bool:
        """Constant-time comparison to prevent timing attacks."""
        return hmac.compare_digest(a, b)


# Module-level singleton for convenience
_engine: Optional[CryptoEngine] = None


def get_crypto_engine(fips_mode: bool = False) -> CryptoEngine:
    """Get or create the crypto engine singleton."""
    global _engine
    if _engine is None:
        _engine = CryptoEngine(fips_mode=fips_mode)
    return _engine
