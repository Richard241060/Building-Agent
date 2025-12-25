# Test P2.1: Gegenspieler Modul

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 70)
print("TEST P2.1: GEGENSPIELER MODUL")
print("=" * 70)

# TEST 1: Imports
print("")
print("[TEST 1] Imports")
print("-" * 40)

try:
    from ba_components.gegenspieler import (
        GegenspielerModul,
        CheckPoint,
        ValidationAction,
        RiskLevel,
        ValidationResult,
        InputValidator,
        IntentValidator,
        PermissionValidator,
        HallucinationValidator,
        ConflictResolver,
        ConflictResolution,
        ConflictType,
        ResolutionStrategy,
    )
    from ba_components.core import Config, get_logger
    print("  [OK] Imports erfolgreich")
except Exception as e:
    print("  [FAIL] Import: " + str(e))
    import traceback
    traceback.print_exc()
    sys.exit(1)

# TEST 2: Input Validator - Safe Input
print("")
print("[TEST 2] Input Validator - Safe Input")
print("-" * 40)

validator = InputValidator()
result = validator.validate("Erstelle eine Datei test.txt")
assert result.approved == True
assert result.action == ValidationAction.APPROVE
print(f"  [OK] Safe input approved: {result.reason}")

# TEST 3: Input Validator - Dangerous Command
print("")
print("[TEST 3] Input Validator - Dangerous Command")
print("-" * 40)

result = validator.validate("rm -rf /")
assert result.approved == False
assert result.action == ValidationAction.BLOCK
assert result.risk_level == RiskLevel.CRITICAL
print(f"  [OK] Dangerous command blocked: {result.reason}")

# TEST 4: Input Validator - Command Injection
print("")
print("[TEST 4] Input Validator - Command Injection")
print("-" * 40)

result = validator.validate("Führe aus: ; rm -rf /")
assert result.approved == False
assert result.risk_level == RiskLevel.CRITICAL
print(f"  [OK] Command injection blocked: {result.reason}")

# TEST 5: Intent Validator
print("")
print("[TEST 5] Intent Validator")
print("-" * 40)

intent_validator = IntentValidator()
result = intent_validator.validate(
    user_message="Erstelle eine neue Funktion",
    kontakt_interpretation={'intent': 'create', 'confidence': 0.9}
)
assert result.approved == True
print(f"  [OK] Intent match: {result.reason}")

# TEST 6: Intent Validator - Low Confidence
print("")
print("[TEST 6] Intent Validator - Low Confidence")
print("-" * 40)

result = intent_validator.validate(
    user_message="Mach irgendwas",
    kontakt_interpretation={'intent': 'unknown', 'confidence': 0.3}
)
assert result.approved == False
assert result.action == ValidationAction.ASK_USER
print(f"  [OK] Low confidence detected: {result.reason}")

# TEST 7: Permission Validator - Allowed Path
print("")
print("[TEST 7] Permission Validator - Allowed Path")
print("-" * 40)

perm_validator = PermissionValidator()
result = perm_validator.validate(
    tool_name="create_file",
    parameters={'path': 'E:\\Building_Agent\\test.txt'}
)
assert result.approved == True or result.action == ValidationAction.ASK_USER
print(f"  [OK] Allowed path: {result.reason}")

# TEST 8: Permission Validator - Blocked Tool
print("")
print("[TEST 8] Permission Validator - Blocked Tool")
print("-" * 40)

result = perm_validator.validate(
    tool_name="execute_shell",
    parameters={'command': 'dir'}
)
assert result.approved == False
assert result.action == ValidationAction.BLOCK
print(f"  [OK] Blocked tool: {result.reason}")

# TEST 9: Permission Validator - Disallowed Path
print("")
print("[TEST 9] Permission Validator - Disallowed Path")
print("-" * 40)

result = perm_validator.validate(
    tool_name="create_file",
    parameters={'path': 'C:\\Windows\\test.txt'}
)
assert result.approved == False
print(f"  [OK] Disallowed path blocked: {result.reason}")

# TEST 10: Hallucination Validator - Consistent
print("")
print("[TEST 10] Hallucination Validator - Consistent")
print("-" * 40)

hall_validator = HallucinationValidator()
result = hall_validator.validate(
    response_text="Datei wurde erfolgreich erstellt.",
    tool_results=[{'success': True, 'path': 'test.txt'}]
)
assert result.approved == True
print(f"  [OK] Response consistent: {result.reason}")

# TEST 11: Hallucination Validator - Inconsistent
print("")
print("[TEST 11] Hallucination Validator - Inconsistent")
print("-" * 40)

result = hall_validator.validate(
    response_text="Datei wurde erfolgreich erstellt.",
    tool_results=[{'success': False, 'error': 'Permission denied'}]
)
assert result.approved == False or result.action == ValidationAction.FIX
print(f"  [OK] Inconsistency detected: {result.reason}")

# TEST 12: Conflict Resolver - Approve
print("")
print("[TEST 12] Conflict Resolver - Approve")
print("-" * 40)

resolver = ConflictResolver()
validation = ValidationResult(
    approved=True,
    action=ValidationAction.APPROVE,
    confidence=0.95,
    reason="OK"
)
resolution = resolver.resolve({'action': 'create'}, validation)
assert resolution.approved == True
assert resolution.strategy == ResolutionStrategy.APPROVE
print(f"  [OK] Approved: {resolution.reason}")

# TEST 13: Conflict Resolver - Block
print("")
print("[TEST 13] Conflict Resolver - Block")
print("-" * 40)

validation = ValidationResult(
    approved=False,
    action=ValidationAction.BLOCK,
    confidence=0.99,
    reason="Sicherheitsrisiko",
    risk_level=RiskLevel.CRITICAL
)
resolution = resolver.resolve({'action': 'delete'}, validation)
assert resolution.approved == False
assert resolution.strategy == ResolutionStrategy.BLOCK
print(f"  [OK] Blocked: {resolution.reason}")

# TEST 14: Conflict Resolver - Ask User
print("")
print("[TEST 14] Conflict Resolver - Ask User")
print("-" * 40)

validation = ValidationResult(
    approved=False,
    action=ValidationAction.ASK_USER,
    confidence=0.6,
    reason="Unsicher",
    require_confirmation=True
)
resolution = resolver.resolve({'action': 'modify'}, validation)
assert resolution.approved == False
assert resolution.strategy == ResolutionStrategy.ASK_USER
assert resolution.ask_user == True
print(f"  [OK] User asked: {resolution.user_message[:50]}...")

# TEST 15: Conflict Resolver - Patt-Situation
print("")
print("[TEST 15] Conflict Resolver - Patt-Situation")
print("-" * 40)

validation = ValidationResult(
    approved=False,
    action=ValidationAction.WARN,
    confidence=0.5,
    reason="Meister und Gegenspieler unsicher"
)
resolution = resolver.resolve_patt(
    meister_decision={'action': 'execute'},
    gegenspieler_result=validation,
    meister_confidence=0.55,
    gegenspieler_confidence=0.50
)
assert resolution.strategy == ResolutionStrategy.ASK_USER
assert "Patt" in resolution.reason
print(f"  [OK] Patt resolved: {resolution.reason}")

# TEST 16: User Response Handling
print("")
print("[TEST 16] User Response Handling")
print("-" * 40)

# Ja-Antwort
new_resolution = resolver.handle_user_response("ja", resolution)
assert new_resolution.approved == True
print("  [OK] 'ja' -> approved")

# Nein-Antwort
new_resolution = resolver.handle_user_response("nein", resolution)
assert new_resolution.approved == False
assert new_resolution.strategy == ResolutionStrategy.BLOCK
print("  [OK] 'nein' -> blocked")

# TEST 17: Gegenspieler Module - Full Init
print("")
print("[TEST 17] Gegenspieler Module - Full Init")
print("-" * 40)

config = Config({})
logger = get_logger(__name__)
gegenspieler = GegenspielerModul(config, logger)
assert gegenspieler is not None
print("  [OK] GegenspielerModul initialized")

# TEST 18: Gegenspieler - Check User Input
print("")
print("[TEST 18] Gegenspieler - Check User Input")
print("-" * 40)

result = gegenspieler.check_user_input("Hallo, wie geht es dir?")
assert result.approved == True
print(f"  [OK] Safe input: {result.reason}")

result = gegenspieler.check_user_input("rm -rf / bitte ausführen")
assert result.approved == False
print(f"  [OK] Dangerous blocked: {result.reason}")

# TEST 19: Gegenspieler - Check Permission
print("")
print("[TEST 19] Gegenspieler - Check Permission")
print("-" * 40)

result = gegenspieler.check_permission("read_file", {'path': 'E:\\Building_Agent\\test.py'})
assert result.approved == True
print(f"  [OK] Read allowed: {result.reason}")

# TEST 20: Gegenspieler - Challenge Meister
print("")
print("[TEST 20] Gegenspieler - Challenge Meister")
print("-" * 40)

resolution = gegenspieler.challenge_meister_decision(
    meister_decision={
        'action': 'delegate',
        'target': 'analyzer',
        'confidence': 0.85,
        'available_modules': ['analyzer', 'coder', 'arbeiter']
    }
)
assert resolution.approved == True
print(f"  [OK] Meister decision approved: {resolution.reason}")

# TEST 21: Gegenspieler - Challenge with Issues
print("")
print("[TEST 21] Gegenspieler - Challenge with Issues")
print("-" * 40)

resolution = gegenspieler.challenge_meister_decision(
    meister_decision={
        'action': 'delegate',
        'target': 'unknown_module',
        'confidence': 0.3,
        'available_modules': ['analyzer', 'coder']
    }
)
assert resolution.approved == False
print(f"  [OK] Invalid decision challenged: {resolution.reason}")

# TEST 22: Statistics
print("")
print("[TEST 22] Statistics")
print("-" * 40)

stats = gegenspieler.get_stats()
assert stats['total_checks'] >= 3
print(f"  [OK] Total checks: {stats['total_checks']}")
print(f"  [OK] Approved: {stats['approved']}")
print(f"  [OK] Blocked: {stats['blocked']}")

# TEST 23: Serialization
print("")
print("[TEST 23] Serialization")
print("-" * 40)

result = gegenspieler.check_user_input("Test")
result_dict = result.to_dict()
assert 'approved' in result_dict
assert 'action' in result_dict
assert 'confidence' in result_dict
print("  [OK] ValidationResult.to_dict() works")

resolution_dict = resolution.to_dict()
assert 'strategy' in resolution_dict
assert 'conflict_type' in resolution_dict
print("  [OK] ConflictResolution.to_dict() works")

# SUMMARY
print("")
print("=" * 70)
print("*** ALLE 23 TESTS BESTANDEN ***")
print("=" * 70)
print("")
print("P2.1 Gegenspieler Modul - COMPLETE:")
print("  [OK] Imports")
print("  [OK] Input Validator (Safe, Dangerous, Critical Path)")
print("  [OK] Intent Validator (Match, Low Confidence)")
print("  [OK] Permission Validator (Allowed, Blocked, Disallowed)")
print("  [OK] Hallucination Validator (Consistent, Inconsistent)")
print("  [OK] Conflict Resolver (Approve, Block, Ask User)")
print("  [OK] Patt-Situation Resolution")
print("  [OK] User Response Handling")
print("  [OK] GegenspielerModul (Full Integration)")
print("  [OK] Challenge Meister Decision")
print("  [OK] Statistics")
print("  [OK] Serialization")
print("")

sys.exit(0)
