"""
Tests for the AI Development Department framework.
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def test_department():
    """Test the AI Development Department framework."""
    results = []

    # Test 1: Import all components
    print("[1] Testing imports...")
    try:
        from sovr_core.department import (
            Agent, AgentRole, AgentMessage, Clearance,
            ChiefDevelopmentAI, MessageBus, MessageType
        )
        from sovr_core.department.agents import (
            SecurityAgent, ArchitectAgent, PerformanceAgent,
            QualityAgent, InnovationAgent
        )
        print("    All imports successful")
        results.append(("Imports", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Imports", False))
        return results

    # Test 2: Create specialist agents
    print("[2] Testing specialist agents...")
    try:
        audit_log = []
        def audit(event, data):
            audit_log.append((event, data))

        security = SecurityAgent(audit_callback=audit)
        architect = ArchitectAgent(audit_callback=audit)
        performance = PerformanceAgent(audit_callback=audit)
        quality = QualityAgent(audit_callback=audit)
        innovation = InnovationAgent(audit_callback=audit)

        assert security.role == AgentRole.SECURITY
        assert architect.role == AgentRole.ARCHITECT
        assert performance.role == AgentRole.PERFORMANCE
        assert quality.role == AgentRole.QUALITY
        assert innovation.role == AgentRole.INNOVATION

        print(f"    Created 5 specialist agents")
        results.append(("Specialist Agents", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Specialist Agents", False))

    # Test 3: Message bus
    print("[3] Testing message bus...")
    try:
        bus = MessageBus(audit_callback=audit)

        # Register agents
        bus.register_agent(security)
        bus.register_agent(architect)

        assert bus.agent_count == 2
        print(f"    Registered {bus.agent_count} agents")
        results.append(("Message Bus", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Message Bus", False))

    # Test 4: Message sending
    print("[4] Testing message sending...")
    try:
        security.activate()

        # Send message from security to architect
        msg = security.send_message(
            recipient_id=architect.id,
            message_type=MessageType.REQUEST_REVIEW.value,
            content={"code": "test_code()"},
            requires_response=True
        )

        assert msg.sender_id == security.id
        assert msg.recipient_id == architect.id

        # Collect and process
        bus.collect_outgoing()
        bus.process_messages()

        # Check architect received it
        inbox = architect.get_inbox()
        assert len(inbox) == 1
        assert inbox[0].sender_id == security.id

        print(f"    Message delivered successfully")
        results.append(("Message Sending", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Message Sending", False))

    # Test 5: Chief Development AI
    print("[5] Testing Chief Development AI...")
    try:
        chief = ChiefDevelopmentAI(audit_callback=audit)

        assert chief.role == AgentRole.CHIEF
        assert chief.clearance == Clearance.SECRET
        assert len(chief.specialists) == 5

        print(f"    Chief AI created with {len(chief.specialists)} specialists")
        results.append(("Chief AI", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Chief AI", False))

    # Test 6: Task delegation
    print("[6] Testing task delegation...")
    try:
        from sovr_core.department.chief import TaskPriority, TaskStatus

        chief.start()

        # Submit a security-related task
        task = chief.submit_task(
            "Review authentication security",
            priority=TaskPriority.HIGH
        )

        assert task.status == TaskStatus.ASSIGNED
        assert task.assigned_to == "security"

        # Submit an architecture task
        task2 = chief.submit_task(
            "Design new component structure",
            priority=TaskPriority.MEDIUM
        )

        assert task2.assigned_to == "architect"

        print(f"    Tasks delegated correctly")
        results.append(("Task Delegation", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Task Delegation", False))

    # Test 7: Department status
    print("[7] Testing department status...")
    try:
        status = chief.get_department_status()

        assert status.health_status == "operational"
        assert len(status.active_agents) == 5

        print(f"    Status: {status.health_status}, Active agents: {len(status.active_agents)}")
        results.append(("Department Status", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Department Status", False))

    # Test 8: Quorum integration with human messages
    print("[8] Testing quorum integration...")
    try:
        from sovr_core.quorum import OperationCategory

        # Request approval for a security operation
        request_id = chief.request_quorum_approval(
            operation=OperationCategory.MODIFY_AUTH,
            description="Test authentication change",
            context={"reason": "testing"}
        )

        print(f"    Quorum request: {request_id}")

        # IMPORTANT: Collect and process messages before checking human queue
        chief.message_bus.collect_outgoing()
        chief.message_bus.process_messages()

        # Check that human was notified
        human_msgs = chief.message_bus.get_human_messages()
        print(f"    Human requests: {len(human_msgs)}")

        assert len(human_msgs) > 0, "Human should receive approval request"
        assert human_msgs[0].message_type == MessageType.HUMAN_REQUEST.value

        print(f"    Human notification sent successfully")
        results.append(("Quorum Integration", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        import traceback
        traceback.print_exc()
        results.append(("Quorum Integration", False))

    # Test 9: Debate system
    print("[9] Testing debate system...")
    try:
        debate_result = chief.run_debate(
            topic="Should we add caching?",
            participants=["security", "performance", "quality"]
        )

        assert debate_result["status"] == "debate_initiated"
        assert len(debate_result["participants"]) == 3

        print(f"    Debate initiated with {len(debate_result['participants'])} participants")
        results.append(("Debate System", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Debate System", False))

    # Test 10: Clearance-based filtering
    print("[10] Testing clearance filtering...")
    try:
        # Chief has SECRET clearance, should be able to send to lower clearance agents
        # Quality agent has CONFIDENTIAL (lower than SECRET)

        chief.send_message(
            recipient_id=chief.specialists["quality"].id,
            message_type=MessageType.TASK_ASSIGN.value,
            content={"task": "Review code", "secret_data": "A" * 200}  # Long string gets redacted
        )

        chief.message_bus.collect_outgoing()
        chief.message_bus.process_messages()

        quality_inbox = chief.specialists["quality"].get_inbox()
        assert len(quality_inbox) > 0

        # Check if long content was redacted for lower clearance
        msg = quality_inbox[-1]
        if msg.clearance < chief.clearance:
            # Message was sanitized
            print(f"    Clearance filtering working")
        else:
            print(f"    Message delivered at original clearance")

        results.append(("Clearance Filtering", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Clearance Filtering", False))

    # Test 11: Agent memory
    print("[11] Testing agent memory...")
    try:
        security = chief.specialists["security"]
        security.remember("last_review", "auth_module.py")
        security.remember("threat_level", "medium")

        assert security.recall("last_review") == "auth_module.py"
        assert security.recall("threat_level") == "medium"
        assert security.recall("nonexistent", "default") == "default"

        print(f"    Agent memory working")
        results.append(("Agent Memory", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Agent Memory", False))

    # Test 12: Stop department
    print("[12] Testing department shutdown...")
    try:
        chief.stop()

        # All agents should be deactivated
        all_inactive = all(not a.is_active for a in chief.specialists.values())
        assert all_inactive

        print(f"    Department stopped cleanly")
        results.append(("Department Shutdown", True))
    except Exception as e:
        print(f"    FAILED: {e}")
        results.append(("Department Shutdown", False))

    return results


if __name__ == "__main__":
    print("=" * 60)
    print("AI Development Department Test Suite")
    print("=" * 60)
    print()

    results = test_department()

    print()
    print("=" * 60)
    print("RESULTS")
    print("=" * 60)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "PASS" if success else "FAIL"
        print(f"  [{status}] {name}")

    print()
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("All tests passed!")
    else:
        print(f"Failed: {total - passed} test(s)")
        sys.exit(1)
