"""Tier 0 Rules + Circuit Breaker - BA1.0 Phase 1 Optimization"""
import re
import time
import threading
from typing import Optional, Callable, Dict, Any
from datetime import datetime

class Tier0Rules:
    """Fast-path for trivial queries - no LLM call needed"""
    def __init__(self):
        self.rules = {
            r"^(hi|hello|hey|hallo|guten morgen|guten tag|moin)$": 
                lambda: "Hello! How can I help you?",
            r"^(status|state)$": 
                lambda: "System running. Check Status tab for details.",
            r"^(help|hilfe|\?)$": 
                lambda: "Just ask naturally - I'll help with tools automatically!",
            r"^(wie geht es|how are you)": 
                lambda: "I'm ready to help!",
            r"^(zeit|time)": 
                lambda: f"Time: {datetime.now().strftime('%H:%M:%S')}",
            r"^(datum|date|heute)": 
                lambda: f"Date: {datetime.now().strftime('%Y-%m-%d')}"
        }
        self.hits = 0
        self.total = 0
    
    def check(self, text: str) -> Optional[str]:
        self.total += 1
        clean = text.lower().strip()
        for pattern, handler in self.rules.items():
            if re.match(pattern, clean):
                self.hits += 1
                return handler()
        return None
    
    def stats(self):
        rate = (self.hits/self.total*100) if self.total > 0 else 0
        return f"Tier0: {self.hits}/{self.total} ({rate:.1f}% hit rate)"

class CircuitBreaker:
    """Timeout protection with fallback"""
    def __init__(self, timeout=30):
        self.timeout = timeout
        self.timeouts = 0
        self.fallbacks = 0
        self.success = 0
    
    def execute(self, primary_fn, fallback_fn=None, timeout=None):
        t = timeout or self.timeout
        result = [None]
        error = [None]
        
        def run():
            try:
                result[0] = primary_fn()
            except Exception as e:
                error[0] = e
        
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        thread.join(timeout=t)
        
        if thread.is_alive():
            self.timeouts += 1
            if fallback_fn:
                self.fallbacks += 1
                return fallback_fn()
            raise TimeoutError(f"Timeout after {t}s")
        
        if error[0]:
            raise error[0]
        
        self.success += 1
        return result[0]
    
    def stats(self):
        total = self.success + self.timeouts
        rate = (self.success/total*100) if total > 0 else 0
        return f"Circuit: {self.success}/{total} ({rate:.1f}% success, {self.fallbacks} fallbacks)"
