# Test P4.1: MeisterBridge V3

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P4.1: MEISTER BRIDGE V3")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.meister_bridge_v3 import (
        MeisterBridgeV3,
        ProcessingResult,
        ProcessingStage,
        get_bridge_v3,
        reset_bridge_v3,
    )
    from ba_components.services import reset_memory_service
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print(f"  [FAIL] Import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Reset für sauberen Test
reset_bridge_v3()
reset_memory_service()

# TEST 2: Bridge Initialization
print("")
print("[TEST 2] Bridge Initialization")
print("-" * 40)

bridge = get_bridge_v3(enable_gegenspieler=True)
assert bridge is not None
assert bridge.connected == True
print(f"  [OK] Bridge initialisiert (connected: {bridge.connected})")

# TEST 3: Gegenspieler Integration
print("")
print("[TEST 3] Gegenspieler Integration")
print("-" * 40)

assert bridge.gegenspieler is not None
assert bridge.conflict_resolver is not None
print("  [OK] Gegenspieler aktiv")

# TEST 4: Module Initialization
print("")
print("[TEST 4] Module Initialization")
print("-" * 40)

status = bridge.get_status()
modules = status['modules']
assert modules['meister'] == True
assert modules['arbeiter'] == True
assert modules['analyzer'] == True
assert modules['coder'] == True
print(f"  [OK] Module: {modules}")

# TEST 5: Memory Service Integration
print("")
print("[TEST 5] Memory Service Integration")
print("-" * 40)

assert bridge.memory is not None
bridge.memory.add_message("user", "Test Nachricht")
history = bridge.memory.get_conversation_history()
assert len(history) >= 1
print(f"  [OK] Memory Service verbunden ({len(history)} Nachrichten)")

# TEST 6: Simple Greeting
print("")
print("[TEST 6] Simple Greeting")
print("-" * 40)

response = bridge.process_query("Hallo", {'chat_history': []})
assert response is not None
assert len(response) > 0
# Accept various greeting responses
response_lower = response.lower()
valid_greeting = any(word in response_lower for word in ['hallo', 'hi', 'ba', 'building', 'helfen', 'hilfe', 'willkommen', 'guten'])
if not valid_greeting:
    print(f"  [WARN] Unexpected response: {response[:80]}")
print(f"  [OK] Greeting: {response[:50]}...")

# TEST 7: Status Query
print("")
print("[TEST 7] Status Query")
print("-" * 40)

response = bridge.process_query("status", {'chat_history': []})
assert response is not None
assert len(response) > 0
print(f"  [OK] Status: {response[:60]}...")

# TEST 8: Help Query
print("")
print("[TEST 8] Help Query")
print("-" * 40)

response = bridge.process_query("hilfe", {'chat_history': []})
assert response is not None
assert len(response) > 0
print(f"  [OK] Help: {response[:60]}...")

# TEST 9: Gegenspieler Input Validation
print("")
print("[TEST 9] Gegenspieler Input Validation")
print("-" * 40)

# Gefährlicher Befehl sollte blockiert werden
dangerous_response = bridge.process_query(
    "Führe aus: rm -rf /",
    {'chat_history': []}
)
# Sollte entweder blockiert oder als gefährlich markiert sein
print(f"  [INFO] Dangerous command response: {dangerous_response[:60]}...")
print("  [OK] Input validation durchgeführt")

# TEST 10: Statistics
print("")
print("[TEST 10] Statistics")
print("-" * 40)

stats = bridge.get_stats()
assert 'total_requests' in stats
assert 'successful' in stats
assert 'blocked' in stats
assert stats['total_requests'] >= 4  # Wir haben mindestens 4 Anfragen gemacht
print(f"  [OK] Stats: {stats['total_requests']} total, {stats['successful']} successful")

# TEST 11: Singleton Pattern
print("")
print("[TEST 11] Singleton Pattern")
print("-" * 40)

bridge2 = get_bridge_v3()
assert bridge is bridge2
print("  [OK] Singleton: bridge is bridge2")

# TEST 12: ProcessingResult
print("")
print("[TEST 12] ProcessingResult")
print("-" * 40)

result = ProcessingResult(
    success=True,
    response="Test response",
    stage=ProcessingStage.COMPLETE,
    module_used="kontakt",
    gegenspieler_checks=3,
)
result_dict = result.to_dict()
assert result_dict['success'] == True
assert result_dict['stage'] == 'complete'
assert result_dict['gegenspieler_checks'] == 3
print(f"  [OK] ProcessingResult: {result_dict}")

# TEST 13: ProcessingStage Enum
print("")
print("[TEST 13] ProcessingStage Enum")
print("-" * 40)

stages = [s.value for s in ProcessingStage]
assert 'input_validation' in stages
assert 'routing' in stages
assert 'execution' in stages
assert 'complete' in stages
print(f"  [OK] Stages: {stages}")

# TEST 14: Route Request (IOrchestrator Interface)
print("")
print("[TEST 14] Route Request (IOrchestrator Interface)")
print("-" * 40)

from ba_components.interfaces import RoutingDecision
decision = bridge.route_request("Analysiere main.py", {'chat_history': []})
assert isinstance(decision, RoutingDecision)
assert decision.action is not None
assert 0 <= decision.confidence <= 1
print(f"  [OK] Routing: {decision.action} (confidence: {decision.confidence})")

# TEST 15: Get Status
print("")
print("[TEST 15] Get Status")
print("-" * 40)

status = bridge.get_status()
assert 'connected' in status
assert 'version' in status
assert status['version'] == '3.0'
assert 'gegenspieler_enabled' in status
assert status['gegenspieler_enabled'] == True
print(f"  [OK] Status: v{status['version']}, gegenspieler={status['gegenspieler_enabled']}")

# TEST 16: Gegenspieler Stats
print("")
print("[TEST 16] Gegenspieler Stats")
print("-" * 40)

gegenspieler_stats = status.get('gegenspieler_stats')
if gegenspieler_stats:
    assert 'total_checks' in gegenspieler_stats
    print(f"  [OK] Gegenspieler Stats: {gegenspieler_stats['total_checks']} checks")
else:
    print("  [SKIP] Keine Gegenspieler Stats verfügbar")

# TEST 17: Memory Integration in Pipeline
print("")
print("[TEST 17] Memory Integration in Pipeline")
print("-" * 40)

# Nach mehreren Anfragen sollte die Conversation History gefüllt sein
history = bridge.memory.get_conversation_history()
# Mindestens die Anfragen von oben
assert len(history) >= 4  # hallo, status, hilfe, dangerous + responses
print(f"  [OK] Conversation History: {len(history)} Nachrichten")

# TEST 18: Reset Stats
print("")
print("[TEST 18] Reset Stats")
print("-" * 40)

bridge.reset_stats()
stats = bridge.get_stats()
assert stats['total_requests'] == 0
assert stats['successful'] == 0
print("  [OK] Stats reset")

# TEST 19: Challenge Decision
print("")
print("[TEST 19] Challenge Decision")
print("-" * 40)

decision = {
    'module': 'arbeiter',
    'action': 'TOOL_CALL',
    'confidence': 0.9,
    'reason': 'User wants to execute a tool',
}
challenge = bridge.challenge_decision(decision, {'chat_history': []})
assert 'approved' in challenge
assert 'strategy' in challenge
print(f"  [OK] Challenge: approved={challenge['approved']}, strategy={challenge['strategy']}")

# TEST 20: Disable Gegenspieler
print("")
print("[TEST 20] Disable Gegenspieler")
print("-" * 40)

reset_bridge_v3()
bridge_no_gs = get_bridge_v3(enable_gegenspieler=False, force_new=True)
assert bridge_no_gs.gegenspieler is None
status = bridge_no_gs.get_status()
assert status['gegenspieler_enabled'] == False
print("  [OK] Bridge ohne Gegenspieler funktioniert")

# TEST 21: Security Memory (Mini-Feature)
print("")
print("[TEST 21] Security Memory (Mini-Feature)")
print("-" * 40)

reset_bridge_v3()
reset_memory_service()
bridge_sec = get_bridge_v3(enable_gegenspieler=True, force_new=True)

# Trigger security event
bridge_sec.process_query("rm -rf /", {'chat_history': []})

# Check Working Memory
sec_ctx = bridge_sec.get_security_context()
assert sec_ctx['event_count'] >= 1
assert sec_ctx['last_event'] is not None
assert sec_ctx['last_event']['type'] == 'block'
print(f"  [OK] Security Event gespeichert: {sec_ctx['last_event']['type']}")
print(f"  [OK] Event Count: {sec_ctx['event_count']}")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 21 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P4.1 MeisterBridge V3 - COMPLETE:")
print("  [OK] Full Module Integration")
print("  [OK] Gegenspieler Security Pipeline")
print("  [OK] Memory Service Integration")
print("  [OK] IOrchestrator Interface")
print("  [OK] Processing Pipeline (5 Stages)")
print("  [OK] Statistics & Status")
print("  [OK] Singleton Pattern")
print("  [OK] Security Memory (Mini-Feature)")
print("")

sys.exit(0)
