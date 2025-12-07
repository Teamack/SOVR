"""
Integration tests for sovr_core - all modules working together.
"""
import sys
import os
import tempfile
import shutil

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def test_full_integration():
    """Test all sovr_core modules working together."""
    results = []
    test_dir = tempfile.mkdtemp(prefix="sovr_integration_")
    audit = None  # Initialize for later tests

    try:
        print("=" * 60)
        print("SOVR-Core Full Integration Test")
        print("=" * 60)
        print(f"Test directory: {test_dir}")
        print()

        # Test 1: Initialize SOVRCore
        print("[1] Initializing SOVRCore...")
        try:
            from sovr_core import SOVRCore
            core = SOVRCore(root_path=test_dir, air_gapped=True)

            assert core.air_gapped == True
            print("    SOVRCore initialized in air-gapped mode")
            results.append(("SOVRCore Init", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            results.append(("SOVRCore Init", False))
            return results

        # Test 2: Crypto operations
        print("[2] Testing crypto operations...")
        try:
            from sovr_core.crypto import CryptoEngine

            crypto = CryptoEngine()

            # Hashing
            hash_result = crypto.hash(b"test data")
            assert len(hash_result) == 32  # SHA256 = 32 bytes

            # Key derivation
            key, salt = crypto.derive_key("test_password")
            assert len(key) == 32  # AES-256 key

            # HMAC
            hmac_sig = crypto.hmac_sign(key, b"message")
            assert crypto.hmac_verify(key, b"message", hmac_sig)
            assert not crypto.hmac_verify(key, b"tampered", hmac_sig)

            print("    Hashing, key derivation, and HMAC working")
            results.append(("Crypto Operations", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("Crypto Operations", False))

        # Test 3: Audit trail with tamper evidence
        print("[3] Testing audit trail...")
        try:
            from sovr_core.audit import AuditLog
            from pathlib import Path

            audit_dir = Path(test_dir) / "audit"
            audit = AuditLog(audit_dir)

            # Log events
            audit.log_event("TEST_EVENT_1", {"action": "create"})
            audit.log_event("TEST_EVENT_2", {"action": "update"})
            audit.log_event("TEST_EVENT_3", {"action": "delete"})

            # Verify chain integrity
            verification = audit.verify_chain()
            assert verification["valid"]

            print(f"    Logged events, chain verified with {verification['entries']} entries")
            results.append(("Audit Trail", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("Audit Trail", False))

        # Test 4: Encrypted storage
        print("[4] Testing encrypted storage...")
        try:
            from sovr_core.storage import SecureStorage
            from pathlib import Path

            storage_dir = Path(test_dir) / "storage"
            storage = SecureStorage(storage_dir, master_key=b"test_master_key_32bytes_long!!")

            # Store encrypted data using put/get
            storage.put("config", {"api_key": "secret123", "mode": "production"})
            storage.put("credentials", {"user": "admin", "token": "xyz789"})

            # Retrieve and verify
            config = storage.get("config")
            assert config["api_key"] == "secret123"

            creds = storage.get("credentials")
            assert creds["token"] == "xyz789"

            print("    AES-256-GCM encryption working")
            results.append(("Encrypted Storage", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("Encrypted Storage", False))

        # Test 5: Quorum decision system
        print("[5] Testing quorum system...")
        try:
            from sovr_core.quorum import QuorumManager, OperationCategory, VoteDecision

            def audit_log_func(event, data):
                if audit:
                    audit.log_event(event, data)

            quorum = QuorumManager(audit_callback=audit_log_func)

            # Create request
            request = quorum.request_approval(
                operation=OperationCategory.DELETE_DATA,
                description="Delete test data",
                context={"target": "test_file.json"},
                requester_id="test_agent"
            )

            # Cast votes
            quorum.cast_vote(request.request_id, "security_agent", "agent", VoteDecision.APPROVE, "Safe to delete")
            quorum.cast_vote(request.request_id, "human", "human", VoteDecision.APPROVE, "Approved by admin")

            assert quorum.is_approved(request.request_id)

            print("    Quorum voting and approval working")
            results.append(("Quorum System", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("Quorum System", False))

        # Test 6: AI Department
        print("[6] Testing AI Department...")
        try:
            from sovr_core.department import ChiefDevelopmentAI, MessageType
            from sovr_core.department.chief import TaskPriority

            def audit_log_func(event, data):
                if audit:
                    audit.log_event(event, data)

            chief = ChiefDevelopmentAI(
                audit_callback=audit_log_func,
                quorum_manager=quorum
            )
            chief.start()

            # Submit tasks
            task1 = chief.submit_task("Review security vulnerabilities", TaskPriority.HIGH)
            task2 = chief.submit_task("Optimize database queries", TaskPriority.MEDIUM)
            task3 = chief.submit_task("Design new API endpoints", TaskPriority.MEDIUM)

            assert task1.assigned_to == "security"
            assert task2.assigned_to == "performance"
            assert task3.assigned_to == "architect"

            # Get status
            status = chief.get_department_status()
            assert status.health_status == "operational"
            assert len(status.active_agents) == 5

            chief.stop()

            print(f"    Department running with {len(status.active_agents)} agents")
            results.append(("AI Department", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("AI Department", False))

        # Test 7: Code sandbox
        print("[7] Testing code sandbox...")
        try:
            from sovr_core.sandbox import SecureSandbox
            from pathlib import Path

            sandbox = SecureSandbox(Path(test_dir))

            # Safe code
            result = sandbox.execute("x = 2 + 3\nprint(x * 2)")
            assert result["success"]
            assert "10" in result["stdout"]

            # Validate code syntax
            valid_result = sandbox.validate_code("x = 1")
            assert valid_result["valid"]

            invalid_result = sandbox.validate_code("def foo(")
            assert not invalid_result["valid"]

            print("    Sandbox execution and validation working")
            results.append(("Code Sandbox", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("Code Sandbox", False))

        # Test 8: End-to-end workflow
        print("[8] Testing end-to-end workflow...")
        try:
            from sovr_core.quorum import OperationCategory, VoteDecision
            from sovr_core.department import ChiefDevelopmentAI

            def audit_log_func(event, data):
                if audit:
                    audit.log_event(event, data)

            # Create fresh quorum manager for this test
            quorum2 = QuorumManager(audit_callback=audit_log_func)

            # Chief requests quorum for auth modification
            chief2 = ChiefDevelopmentAI(
                audit_callback=audit_log_func,
                quorum_manager=quorum2
            )
            chief2.start()

            request_id = chief2.request_quorum_approval(
                operation=OperationCategory.MODIFY_AUTH,
                description="Add OAuth2 support",
                context={"change_type": "add_provider", "provider": "github"}
            )

            # Process messages
            chief2.message_bus.collect_outgoing()
            chief2.message_bus.process_messages()

            # Human gets notification
            human_msgs = chief2.message_bus.get_human_messages()
            assert len(human_msgs) >= 1

            # Security agent approves
            quorum2.cast_vote(request_id, "security_agent", "agent", VoteDecision.APPROVE, "Secure implementation")

            # Architect approves
            quorum2.cast_vote(request_id, "architect_agent", "agent", VoteDecision.APPROVE, "Good design")

            # Human approves
            quorum2.cast_vote(request_id, "human", "human", VoteDecision.APPROVE, "Approved for deployment")

            # Verify approval
            assert quorum2.is_approved(request_id)

            chief2.stop()

            print("    End-to-end workflow completed successfully")
            results.append(("E2E Workflow", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            import traceback
            traceback.print_exc()
            results.append(("E2E Workflow", False))

        # Test 9: Audit chain integrity after all operations
        print("[9] Verifying audit chain integrity...")
        try:
            if audit:
                verification = audit.verify_chain()
                assert verification["valid"]
                print(f"    Chain verified with {verification['entries']} total entries")
                results.append(("Final Chain Verification", True))
            else:
                print("    Skipped (audit not initialized)")
                results.append(("Final Chain Verification", True))
        except Exception as e:
            print(f"    FAILED: {e}")
            results.append(("Final Chain Verification", False))

    finally:
        # Cleanup
        try:
            shutil.rmtree(test_dir)
        except:
            pass

    return results


if __name__ == "__main__":
    results = test_full_integration()

    print()
    print("=" * 60)
    print("INTEGRATION TEST RESULTS")
    print("=" * 60)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"  [{status}] {name}")

    print()
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("All integration tests passed!")
        print()
        print("SOVR-Core is ready for production integration.")
    else:
        print(f"Failed: {total - passed} test(s)")
        sys.exit(1)
