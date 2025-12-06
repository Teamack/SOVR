"""
SOVR-Core: Defense-Grade Certifiable Core

This module contains the minimal, auditable core of SOVR designed for:
- FedRAMP High baseline compliance
- FIPS 140-3 cryptographic validation
- Air-gap capable operation
- SOC 2 Type II attestation path

Target: <5,000 lines of code for reasonable audit scope.

Security Classification: UNCLASSIFIED // FOR OFFICIAL USE ONLY (when deployed)
"""

__version__ = "0.1.0-alpha"
__security_level__ = "DEVELOPMENT"  # DEVELOPMENT | STAGING | PRODUCTION | CLASSIFIED

from .core import SOVRCore

__all__ = ["SOVRCore", "__version__", "__security_level__"]
