"""
Tests for sovr_core.crypto module.

Security-critical tests for cryptographic primitives.
"""

import pytest
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from sovr_core.crypto import CryptoEngine, get_crypto_engine


class TestCryptoEngine:
    """Test CryptoEngine class."""

    @pytest.fixture
    def engine(self):
        """Create a fresh CryptoEngine instance."""
        return CryptoEngine()

    def test_hash_sha256_consistency(self, engine):
        """Same input should produce same SHA-256 hash."""
        data = b"test data for hashing"
        hash1 = engine.hash(data, "sha256")
        hash2 = engine.hash(data, "sha256")
        assert hash1 == hash2

    def test_hash_sha384_consistency(self, engine):
        """Same input should produce same SHA-384 hash."""
        data = b"test data for hashing"
        hash1 = engine.hash(data, "sha384")
        hash2 = engine.hash(data, "sha384")
        assert hash1 == hash2

    def test_hash_sha512_consistency(self, engine):
        """Same input should produce same SHA-512 hash."""
        data = b"test data for hashing"
        hash1 = engine.hash(data, "sha512")
        hash2 = engine.hash(data, "sha512")
        assert hash1 == hash2

    def test_hash_sensitivity(self, engine):
        """Different input should produce different hash."""
        hash1 = engine.hash(b"test1")
        hash2 = engine.hash(b"test2")
        assert hash1 != hash2

    def test_hash_length(self, engine):
        """Hash should have correct length."""
        data = b"test"
        assert len(engine.hash(data, "sha256")) == 32  # 256 bits = 32 bytes
        assert len(engine.hash(data, "sha384")) == 48  # 384 bits = 48 bytes
        assert len(engine.hash(data, "sha512")) == 64  # 512 bits = 64 bytes

    def test_hash_hex(self, engine):
        """Hash hex should return hexadecimal string."""
        data = b"test"
        result = engine.hash_hex(data)
        assert isinstance(result, str)
        assert len(result) == 64  # SHA-256 hex = 64 chars
        assert all(c in '0123456789abcdef' for c in result)

    def test_hmac_sign_verify(self, engine):
        """HMAC signature should verify correctly."""
        key = engine.random_bytes(32)
        message = b"secret message to sign"

        signature = engine.hmac_sign(key, message)
        assert engine.hmac_verify(key, message, signature)

    def test_hmac_tamper_detection(self, engine):
        """Tampered message should fail HMAC verification."""
        key = engine.random_bytes(32)
        original = b"original message"
        tampered = b"tampered message"

        signature = engine.hmac_sign(key, original)
        assert not engine.hmac_verify(key, tampered, signature)

    def test_hmac_wrong_key_fails(self, engine):
        """Wrong key should fail HMAC verification."""
        key1 = engine.random_bytes(32)
        key2 = engine.random_bytes(32)
        message = b"message"

        signature = engine.hmac_sign(key1, message)
        assert not engine.hmac_verify(key2, message, signature)

    def test_random_bytes_length(self, engine):
        """Random bytes should have correct length."""
        for length in [16, 32, 64, 128]:
            result = engine.random_bytes(length)
            assert len(result) == length

    def test_random_bytes_uniqueness(self, engine):
        """Random bytes should be unique each call."""
        results = [engine.random_bytes(32) for _ in range(10)]
        assert len(set(results)) == 10  # All unique

    def test_random_hex(self, engine):
        """Random hex should have correct length and format."""
        result = engine.random_hex(16)
        assert len(result) == 32  # 16 bytes = 32 hex chars
        assert all(c in '0123456789abcdef' for c in result)

    def test_derive_key_deterministic(self, engine):
        """Same password and salt should produce same key."""
        password = "test_password"
        salt = b"fixed_salt_32_bytes_here_12345"

        key1, _ = engine.derive_key(password, salt)
        key2, _ = engine.derive_key(password, salt)
        assert key1 == key2

    def test_derive_key_different_passwords(self, engine):
        """Different passwords should produce different keys."""
        salt = b"fixed_salt_32_bytes_here_12345"

        key1, _ = engine.derive_key("password1", salt)
        key2, _ = engine.derive_key("password2", salt)
        assert key1 != key2

    def test_derive_key_different_salts(self, engine):
        """Different salts should produce different keys."""
        password = "same_password"

        key1, salt1 = engine.derive_key(password, None)
        key2, salt2 = engine.derive_key(password, None)
        # With random salts, keys should differ
        assert key1 != key2

    def test_derive_key_minimum_iterations(self, engine):
        """Should reject less than 100000 iterations."""
        with pytest.raises(ValueError):
            engine.derive_key("password", iterations=1000)

    def test_constant_time_compare_equal(self, engine):
        """Equal values should return True."""
        a = b"test_value"
        b = b"test_value"
        assert engine.constant_time_compare(a, b)

    def test_constant_time_compare_different(self, engine):
        """Different values should return False."""
        a = b"value_a"
        b = b"value_b"
        assert not engine.constant_time_compare(a, b)

    def test_unsupported_algorithm(self, engine):
        """Unsupported algorithm should raise ValueError."""
        with pytest.raises(ValueError):
            engine.hash(b"test", "md5")


class TestCryptoEngineSingleton:
    """Test singleton pattern for CryptoEngine."""

    def test_get_crypto_engine_singleton(self):
        """get_crypto_engine should return same instance."""
        engine1 = get_crypto_engine()
        engine2 = get_crypto_engine()
        assert engine1 is engine2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
