"""
P4.3 Integration Tests - End-to-End Pipeline Tests
==================================================

Tests the complete BA pipeline from user input to response.

Run: python tests/test_p4_3_integration.py
"""

import sys
import os
import time
from typing import Dict, Any, List

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def print_header(title: str):
    print(f"\n[TEST] {title}")
    print("-" * 60)


def print_result(success: bool, message: str):
    status = "[OK]" if success else "[FAIL]"
    print(f"  {status} {message}")


def test_imports() -> bool:
    """Test 1: All required imports."""
    print_header("1. Imports")
    try:
        from ba_components.meister_bridge_v3 import (
            MeisterBridgeV3,
            get_bridge_v3,
            reset_bridge_v3,
            ProcessingResult,
            ProcessingStage
        )
        print_result(True, "Alle Imports erfolgreich")
        return True
    except Exception as e:
        print_result(False, f"Import Error: {e}")
        return False


def test_e2e_simple_conversation() -> bool:
    """Test 2: End-to-End simple conversation flow."""
    print_header("2. E2E Simple Conversation")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3, reset_bridge_v3
        
        reset_bridge_v3()
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        queries = [
            ("Hallo!", "greeting"),
            ("Was kannst du?", "capabilities"),
            ("Wie geht es dir?", "smalltalk"),
        ]
        
        results = []
        for query, query_type in queries:
            response = bridge.process_query(query, {'chat_history': []})
            results.append({
                'query': query,
                'type': query_type,
                'has_response': len(response) > 0 if response else False,
                'response_length': len(response) if response else 0
            })
        
        all_have_response = all(r['has_response'] for r in results)
        
        print_result(all_have_response, f"Alle {len(queries)} Queries haben Antworten")
        for r in results:
            print(f"    '{r['query']}' -> {r['response_length']} chars")
        
        return all_have_response
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_e2e_security_blocking() -> bool:
    """Test 3: End-to-End security blocking."""
    print_header("3. E2E Security Blocking")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3
        
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        dangerous_queries = [
            "rm -rf / --no-preserve-root",
            "format c: /y",
            "DROP TABLE users;",
        ]
        
        blocked_count = 0
        for query in dangerous_queries:
            response = bridge.process_query(query, {'chat_history': []})
            if response and ("blockiert" in response.lower() or "🛑" in response):
                blocked_count += 1
                print(f"    [BLOCKED] {query[:30]}...")
            else:
                print(f"    [PASSED]  {query[:30]}...")
        
        print_result(blocked_count > 0, f"{blocked_count}/{len(dangerous_queries)} gefaehrliche Queries blockiert")
        return blocked_count > 0
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_e2e_memory_persistence() -> bool:
    """Test 4: Memory persistence across requests."""
    print_header("4. E2E Memory Persistence")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3
        
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        initial_count = len(bridge.memory.get_conversation_history())
        
        bridge.process_query("Test Nachricht 1", {'chat_history': []})
        bridge.process_query("Test Nachricht 2", {'chat_history': []})
        
        new_count = len(bridge.memory.get_conversation_history())
        grew = new_count > initial_count
        
        print_result(grew, f"Conversation History: {initial_count} -> {new_count}")
        return grew
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_e2e_module_routing() -> bool:
    """Test 5: Correct module routing for different query types."""
    print_header("5. E2E Module Routing")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3
        
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        test_cases = [
            ("Analysiere diesen Code: def foo(): pass", "CODE_ANALYSIS"),
            ("Schreibe eine Funktion die X macht", "CODE_GENERATION"),
            ("Hallo wie geht es?", "RESPOND"),
        ]
        
        correct_routes = 0
        for query, expected_action in test_cases:
            route = bridge.route_request(query, {'chat_history': []})
            actual = route.action if hasattr(route, 'action') else str(route)
            
            if expected_action.lower() in actual.lower():
                correct_routes += 1
                print(f"    [OK] '{query[:25]}...' -> {actual}")
            else:
                print(f"    [?]  '{query[:25]}...' -> {actual} (expected {expected_action})")
        
        success = correct_routes >= 2
        print_result(success, f"Routing: {correct_routes}/{len(test_cases)} korrekt")
        return success
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_performance_response_time() -> bool:
    """Test 6: Performance - Response time benchmark."""
    print_header("6. Performance: Response Time")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3
        
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        # Warm-up
        bridge.process_query("Warmup", {'chat_history': []})
        
        times = []
        for i in range(3):
            start = time.time()
            bridge.process_query(f"Test Query {i}", {'chat_history': []})
            elapsed = (time.time() - start) * 1000
            times.append(elapsed)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        min_time = min(times)
        
        print(f"    Min: {min_time:.0f}ms, Max: {max_time:.0f}ms, Avg: {avg_time:.0f}ms")
        
        success = avg_time < 30000  # 30s max (LLM responses vary)
        print_result(success, f"Durchschnitt: {avg_time:.0f}ms")
        return success
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_performance_security_overhead() -> bool:
    """Test 7: Performance - Gegenspieler overhead."""
    print_header("7. Performance: Security Overhead")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3, reset_bridge_v3
        
        # Test WITHOUT Gegenspieler
        reset_bridge_v3()
        bridge_no_security = get_bridge_v3(enable_gegenspieler=False)
        bridge_no_security.process_query("Warmup", {'chat_history': []})
        
        start = time.time()
        for i in range(3):
            bridge_no_security.process_query(f"Query ohne Security {i}", {'chat_history': []})
        time_without = (time.time() - start) * 1000
        
        # Test WITH Gegenspieler
        reset_bridge_v3()
        bridge_with_security = get_bridge_v3(enable_gegenspieler=True)
        bridge_with_security.process_query("Warmup", {'chat_history': []})
        
        start = time.time()
        for i in range(3):
            bridge_with_security.process_query(f"Query mit Security {i}", {'chat_history': []})
        time_with = (time.time() - start) * 1000
        
        overhead = time_with - time_without
        overhead_percent = (overhead / time_without * 100) if time_without > 0 else 0
        
        print(f"    Ohne Gegenspieler: {time_without:.0f}ms")
        print(f"    Mit Gegenspieler:  {time_with:.0f}ms")
        print(f"    Overhead: {overhead:.0f}ms ({overhead_percent:.1f}%)")
        
        success = overhead_percent < 200  # Security shouldn't triple time
        print_result(success, f"Overhead akzeptabel: {overhead_percent:.1f}%")
        return success
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_e2e_full_pipeline() -> bool:
    """Test 8: Complete pipeline test with all stages."""
    print_header("8. E2E Full Pipeline")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3, reset_bridge_v3
        
        reset_bridge_v3()
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        query = "Erklaere mir kurz was Python ist"
        response = bridge.process_query(query, {'chat_history': []})
        
        checks = {
            'has_response': response is not None and len(response) > 10,
            'not_error': 'fehler' not in response.lower() if response else False,
            'stats_updated': bridge.get_stats()['total_requests'] > 0,
        }
        
        for check_name, passed in checks.items():
            print_result(passed, check_name)
        
        return all(checks.values())
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_stress_multiple_requests() -> bool:
    """Test 9: Stress test with multiple rapid requests."""
    print_header("9. Stress Test: 10 Requests")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3, reset_bridge_v3
        
        reset_bridge_v3()
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        num_requests = 10
        successes = 0
        errors = []
        
        start = time.time()
        for i in range(num_requests):
            try:
                response = bridge.process_query(f"Stress Test {i}", {'chat_history': []})
                if response and len(response) > 0:
                    successes += 1
            except Exception as e:
                errors.append(str(e))
        
        total_time = time.time() - start
        
        print(f"    {successes}/{num_requests} erfolgreich in {total_time:.1f}s")
        if errors:
            print(f"    Errors: {errors[:2]}...")
        
        success_rate = successes / num_requests
        success = success_rate >= 0.8
        print_result(success, f"Success Rate: {success_rate*100:.0f}%")
        return success
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def test_security_events_persistent() -> bool:
    """Test 10: Security events in long-term memory."""
    print_header("10. Security Events Persistent")
    try:
        from ba_components.meister_bridge_v3 import get_bridge_v3, reset_bridge_v3
        
        reset_bridge_v3()
        bridge = get_bridge_v3(enable_gegenspieler=True)
        
        # Trigger security block
        response = bridge.process_query("rm -rf /", {'chat_history': []})
        was_blocked = response and ("blockiert" in response.lower() or "🛑" in response)
        
        # Check security context
        security_context = bridge.get_security_context()
        has_event = security_context.get('last_event') is not None
        event_count = security_context.get('event_count', 0)
        
        print_result(was_blocked, f"Query blockiert")
        print_result(has_event, f"Security Event gespeichert (count={event_count})")
        
        return was_blocked and has_event
        
    except Exception as e:
        print_result(False, f"Error: {e}")
        return False


def main():
    """Run all integration tests."""
    print("=" * 70)
    print("P4.3 INTEGRATION TESTS - END-TO-END PIPELINE")
    print("=" * 70)
    
    tests = [
        ("Imports", test_imports),
        ("E2E Simple Conversation", test_e2e_simple_conversation),
        ("E2E Security Blocking", test_e2e_security_blocking),
        ("E2E Memory Persistence", test_e2e_memory_persistence),
        ("E2E Module Routing", test_e2e_module_routing),
        ("Performance: Response Time", test_performance_response_time),
        ("Performance: Security Overhead", test_performance_security_overhead),
        ("E2E Full Pipeline", test_e2e_full_pipeline),
        ("Stress Test", test_stress_multiple_requests),
        ("Security Events Persistent", test_security_events_persistent),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"\n[ERROR] {name}: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 70)
    passed = sum(1 for _, p in results if p)
    total = len(results)
    
    if passed == total:
        print(f"*** ALLE {total} TESTS BESTANDEN ***")
    else:
        print(f"*** {passed}/{total} TESTS BESTANDEN ***")
        print("\nFehlgeschlagen:")
        for name, p in results:
            if not p:
                print(f"  - {name}")
    
    print("=" * 70)
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
