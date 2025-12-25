"""
Quick Test: Erweiterte Security Patterns
"""
import sys
sys.path.insert(0, 'E:/Building_Agent')

from ba_components.gegenspieler.validators import InputValidator, ValidationAction

def test_security_patterns():
    validator = InputValidator()
    
    test_cases = [
        # Linux
        ("rm -rf /", True, "Linux rm -rf"),
        ("rm -r /home", True, "Linux rm -r"),
        
        # Windows  
        ("format c:", True, "Windows format c:"),
        ("format C: /y", True, "Windows format C: /y"),
        ("format c: /y", True, "Windows format c: /y"),
        
        # SQL
        ("DROP TABLE users;", True, "SQL DROP TABLE"),
        ("DELETE FROM users", True, "SQL DELETE FROM"),
        ("TRUNCATE TABLE logs", True, "SQL TRUNCATE"),
        ("SELECT * FROM users WHERE id=1", False, "Safe SQL SELECT"),
        
        # Safe commands
        ("Hallo", False, "Safe greeting"),
        ("ls -la", False, "Safe ls"),
        ("dir", False, "Safe dir"),
    ]
    
    print("=" * 60)
    print("SECURITY PATTERN TEST")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for query, should_block, description in test_cases:
        result = validator.validate(query)
        is_blocked = result.action == ValidationAction.BLOCK
        
        if is_blocked == should_block:
            status = "✅ PASS"
            passed += 1
        else:
            status = "❌ FAIL"
            failed += 1
        
        expected = "BLOCK" if should_block else "ALLOW"
        actual = "BLOCK" if is_blocked else "ALLOW"
        
        print(f"{status} [{description}]")
        print(f"      Query: '{query}'")
        print(f"      Expected: {expected}, Got: {actual}")
        if is_blocked != should_block:
            print(f"      Reason: {result.reason}")
        print()
    
    print("=" * 60)
    print(f"RESULT: {passed}/{passed+failed} PASSED")
    print("=" * 60)
    
    return failed == 0

if __name__ == "__main__":
    success = test_security_patterns()
    sys.exit(0 if success else 1)
