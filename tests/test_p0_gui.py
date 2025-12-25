# Test P0 GUI - Quick test for BA GUI

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_foundation():
    results = []
    
    try:
        from ba_components.core import (
            BAException, RecoverableError, TransientError,
            ErrorHandler, ThreadSafeSingleton, LifecycleManager,
            InitPhase, StateManager,
        )
        results.append("[OK] Imports")
    except Exception as e:
        results.append("[FAIL] Import: " + str(e))
        return "\n".join(results)
    
    try:
        err = TransientError("Test", retry_after=2.0)
        assert err.retry_after == 2.0
        results.append("[OK] TransientError")
    except Exception as e:
        results.append("[FAIL] TransientError: " + str(e))
    
    try:
        result = ErrorHandler.handle(TransientError("Test"))
        assert result['recoverable'] == True
        results.append("[OK] ErrorHandler")
    except Exception as e:
        results.append("[FAIL] ErrorHandler: " + str(e))
    
    try:
        counter = [0]
        singleton = ThreadSafeSingleton(lambda: counter.__setitem__(0, counter[0]+1) or counter[0])
        v1 = singleton.get()
        v2 = singleton.get()
        assert v1 == v2 == 1
        results.append("[OK] ThreadSafeSingleton")
    except Exception as e:
        results.append("[FAIL] Singleton: " + str(e))
    
    try:
        manager = LifecycleManager()
        manager.register(InitPhase.CORE, 'test', lambda c: {'status': 'ok'})
        components = manager.initialize_all()
        assert components['test']['status'] == 'ok'
        manager.shutdown()
        results.append("[OK] LifecycleManager")
    except Exception as e:
        results.append("[FAIL] Lifecycle: " + str(e))
    
    try:
        state_mgr = StateManager()
        session = state_mgr.get_session("test123")
        session.add_message("user", "Test")
        assert len(session.chat_history) == 1
        results.append("[OK] StateManager")
    except Exception as e:
        results.append("[FAIL] State: " + str(e))
    
    results.append("")
    results.append("=" * 40)
    passed = sum(1 for r in results if r.startswith("[OK]"))
    total = sum(1 for r in results if r.startswith("[OK]") or r.startswith("[FAIL]"))
    results.append("P0 Foundation: " + str(passed) + "/" + str(total) + " Tests OK")
    
    return "\n".join(results)


if __name__ == "__main__":
    print(test_foundation())
