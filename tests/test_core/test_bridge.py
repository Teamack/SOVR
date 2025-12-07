"""
Tests for the core_bridge integration module.
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def test_bridge():
    """Test the core bridge integration."""
    results = []

    print("=" * 60)
    print("Core Bridge Integration Tests")
    print("=" * 60)
    print()

    # Test 1: Import bridge
    print("[1] Testing bridge imports...")
    try:
        from app.core_bridge import (
            get_core,
            get_department,
            get_quorum,
            submit_task,
            get_department_status,
            request_security_approval,
            approve_request,
            is_request_approved,
            log_event,
            with_audit,
            shutdown_department
        )
        print("    All imports successful")
        results.append(("Bridge Imports", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Bridge Imports", False))
        return results

    # Test 2: Get core
    print("[2] Testing get_core()...")
    try:
        core = get_core(".")
        assert core is not None
        print(f"    Core initialized: {type(core).__name__}")
        results.append(("Get Core", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Get Core", False))

    # Test 3: Get department
    print("[3] Testing get_department()...")
    try:
        dept = get_department()
        assert dept is not None
        print(f"    Department initialized: {type(dept).__name__}")
        results.append(("Get Department", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Get Department", False))

    # Test 4: Submit task
    print("[4] Testing submit_task()...")
    try:
        task = submit_task("Test security review", priority="HIGH")
        assert task is not None
        assert hasattr(task, 'id')
        print(f"    Task created: {task.id}")
        results.append(("Submit Task", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Submit Task", False))

    # Test 5: Get department status
    print("[5] Testing get_department_status()...")
    try:
        status = get_department_status()
        assert "health_status" in status
        assert "active_agents" in status
        print(f"    Status: {status['health_status']}, Agents: {len(status['active_agents'])}")
        results.append(("Department Status", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Department Status", False))

    # Test 6: Request security approval
    print("[6] Testing security approval workflow...")
    try:
        request_id = request_security_approval(
            operation="modify_auth",
            description="Add test authentication",
            context={"test": True}
        )
        assert request_id is not None
        print(f"    Request created: {request_id}")

        # Cast approval
        quorum = get_quorum()
        from sovr_core.quorum import VoteDecision
        quorum.cast_vote(request_id, "security_agent", "agent", VoteDecision.APPROVE, "Test")
        quorum.cast_vote(request_id, "architect_agent", "agent", VoteDecision.APPROVE, "Test")
        approve_request(request_id, reason="Approved for testing")

        assert is_request_approved(request_id)
        print(f"    Request approved!")

        results.append(("Security Approval", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Security Approval", False))

    # Test 7: Log event
    print("[7] Testing log_event()...")
    try:
        log_event("BRIDGE_TEST", {"test": "successful"}, "INFO")
        print("    Event logged")
        results.append(("Log Event", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Log Event", False))

    # Test 8: with_audit decorator
    print("[8] Testing @with_audit decorator...")
    try:
        @with_audit("test_operation")
        def test_function(value):
            return value * 2

        result = test_function(21)
        assert result == 42
        print(f"    Audited function returned: {result}")
        results.append(("Audit Decorator", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Audit Decorator", False))

    # Test 9: Shutdown
    print("[9] Testing shutdown_department()...")
    try:
        shutdown_department()
        print("    Department shutdown complete")
        results.append(("Shutdown", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Shutdown", False))

    return results


if __name__ == "__main__":
    results = test_bridge()

    print()
    print("=" * 60)
    print("BRIDGE TEST RESULTS")
    print("=" * 60)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"  [{status}] {name}")

    print()
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("All bridge tests passed!")
    else:
        print(f"Failed: {total - passed} test(s)")
        sys.exit(1)
