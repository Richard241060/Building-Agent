"""
BA Performance Monitor - Echtzeit-Timing für GUI

Trackt alle Operationen mit Zeitstempeln und zeigt:
- Aktuelle Phase
- Laufzeit pro Phase
- Gesamt-Laufzeit
- Stoppuhr

Verwendung:
    from ba_performance_monitor import PerformanceMonitor, get_monitor
    
    monitor = get_monitor()
    monitor.start_phase("LLM-Aufruf")
    # ... operation ...
    monitor.end_phase()
"""

import time
import threading
from datetime import datetime
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field


@dataclass
class PhaseRecord:
    """Aufzeichnung einer Phase."""
    name: str
    start_time: float
    end_time: Optional[float] = None
    
    @property
    def duration_ms(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return (time.time() - self.start_time) * 1000
    
    @property
    def is_running(self) -> bool:
        return self.end_time is None


@dataclass
class RequestRecord:
    """Aufzeichnung eines kompletten Requests."""
    request_id: str
    message: str
    start_time: float
    end_time: Optional[float] = None
    phases: List[PhaseRecord] = field(default_factory=list)
    
    @property
    def total_duration_ms(self) -> float:
        if self.end_time:
            return (self.end_time - self.start_time) * 1000
        return (time.time() - self.start_time) * 1000
    
    @property
    def current_phase(self) -> Optional[str]:
        for phase in reversed(self.phases):
            if phase.is_running:
                return phase.name
        return None


class PerformanceMonitor:
    """
    Echtzeit Performance-Monitor für BA.
    
    Thread-safe Singleton für globalen Zugriff.
    """
    
    _instance = None
    _lock = threading.RLock()  # RLock für rekursive Aufrufe (Deadlock-Fix)
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self._current_request: Optional[RequestRecord] = None
        self._history: List[RequestRecord] = []
        self._max_history = 100
        self._callbacks: List[Callable] = []
        self._request_counter = 0
    
    def start_request(self, message: str) -> str:
        """Starte einen neuen Request."""
        with self._lock:
            self._request_counter += 1
            request_id = f"REQ-{self._request_counter:04d}"
            
            self._current_request = RequestRecord(
                request_id=request_id,
                message=message[:100],  # Truncate
                start_time=time.time()
            )
            
            self._notify_callbacks()
            return request_id
    
    def end_request(self):
        """Beende den aktuellen Request."""
        with self._lock:
            if self._current_request:
                # Beende alle offenen Phasen
                for phase in self._current_request.phases:
                    if phase.is_running:
                        phase.end_time = time.time()
                
                self._current_request.end_time = time.time()
                
                # Zur History hinzufügen
                self._history.append(self._current_request)
                if len(self._history) > self._max_history:
                    self._history.pop(0)
                
                self._current_request = None
                self._notify_callbacks()
    
    def start_phase(self, name: str):
        """Starte eine neue Phase im aktuellen Request."""
        with self._lock:
            if self._current_request:
                # Beende vorherige laufende Phase
                for phase in self._current_request.phases:
                    if phase.is_running:
                        phase.end_time = time.time()
                
                # Neue Phase starten
                self._current_request.phases.append(PhaseRecord(
                    name=name,
                    start_time=time.time()
                ))
                
                self._notify_callbacks()
    
    def end_phase(self, name: Optional[str] = None):
        """Beende eine Phase (optional nach Name)."""
        with self._lock:
            if self._current_request:
                for phase in reversed(self._current_request.phases):
                    if phase.is_running:
                        if name is None or phase.name == name:
                            phase.end_time = time.time()
                            break
                
                self._notify_callbacks()
    
    def get_status(self) -> Dict:
        """Hole aktuellen Status für GUI."""
        with self._lock:
            if not self._current_request:
                return {
                    'active': False,
                    'message': 'Idle',
                    'current_phase': None,
                    'elapsed_ms': 0,
                    'phase_elapsed_ms': 0,
                    'phases': []
                }
            
            req = self._current_request
            current_phase = req.current_phase
            
            # Phase-Dauer
            phase_elapsed = 0
            if current_phase:
                for phase in reversed(req.phases):
                    if phase.is_running:
                        phase_elapsed = phase.duration_ms
                        break
            
            return {
                'active': True,
                'request_id': req.request_id,
                'message': req.message,
                'current_phase': current_phase,
                'elapsed_ms': req.total_duration_ms,
                'phase_elapsed_ms': phase_elapsed,
                'phases': [
                    {
                        'name': p.name,
                        'duration_ms': p.duration_ms,
                        'running': p.is_running
                    }
                    for p in req.phases
                ]
            }
    
    def get_status_text(self) -> str:
        """Hole Status als formatierter Text für GUI."""
        status = self.get_status()
        
        if not status['active']:
            return "⏸️ Bereit"
        
        elapsed = status['elapsed_ms'] / 1000
        phase = status['current_phase'] or 'Unbekannt'
        phase_elapsed = status['phase_elapsed_ms'] / 1000
        
        lines = [
            f"⏱️ Gesamt: {elapsed:.1f}s",
            f"📍 Phase: {phase}",
            f"   └─ {phase_elapsed:.1f}s",
            "",
            "Phasen-Verlauf:"
        ]
        
        for p in status['phases']:
            icon = "🔄" if p['running'] else "✅"
            dur = p['duration_ms'] / 1000
            lines.append(f"  {icon} {p['name']}: {dur:.2f}s")
        
        return "\n".join(lines)
    
    def get_history_summary(self) -> str:
        """Hole Zusammenfassung der letzten Requests."""
        if not self._history:
            return "Keine Historie verfügbar."
        
        lines = ["📊 Letzte Requests:", ""]
        
        for req in reversed(self._history[-10:]):
            dur = req.total_duration_ms / 1000
            lines.append(f"  {req.request_id}: {dur:.1f}s - {req.message[:30]}...")
        
        # Statistiken
        if len(self._history) >= 3:
            durations = [r.total_duration_ms for r in self._history]
            avg = sum(durations) / len(durations) / 1000
            min_d = min(durations) / 1000
            max_d = max(durations) / 1000
            
            lines.extend([
                "",
                "📈 Statistiken:",
                f"  Ø Dauer: {avg:.1f}s",
                f"  Min: {min_d:.1f}s | Max: {max_d:.1f}s"
            ])
        
        return "\n".join(lines)
    
    def register_callback(self, callback: Callable):
        """Registriere Callback für Status-Updates."""
        self._callbacks.append(callback)
    
    def _notify_callbacks(self):
        """Benachrichtige alle registrierten Callbacks."""
        status = self.get_status()
        for callback in self._callbacks:
            try:
                callback(status)
            except Exception as e:
                print(f"⚠️ Callback error: {e}")
    
    def reset(self):
        """Setze Monitor zurück."""
        with self._lock:
            self._current_request = None
            self._history.clear()
            self._request_counter = 0


# Singleton-Zugriff
def get_monitor() -> PerformanceMonitor:
    """Hole Performance-Monitor Singleton."""
    return PerformanceMonitor()


# Convenience Decorator
def timed_phase(phase_name: str):
    """Decorator für automatisches Phase-Timing."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            monitor = get_monitor()
            monitor.start_phase(phase_name)
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                monitor.end_phase(phase_name)
        return wrapper
    return decorator


# Context Manager
class TimedPhase:
    """Context Manager für Phase-Timing."""
    
    def __init__(self, name: str):
        self.name = name
        self.monitor = get_monitor()
    
    def __enter__(self):
        self.monitor.start_phase(self.name)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.monitor.end_phase(self.name)
        return False


# Test
if __name__ == "__main__":
    import time
    
    monitor = get_monitor()
    
    # Simuliere Request
    monitor.start_request("Test-Anfrage: Was ist 2+2?")
    
    monitor.start_phase("Eingabe-Validierung")
    time.sleep(0.1)
    
    monitor.start_phase("MeisterBridge")
    time.sleep(0.5)
    
    monitor.start_phase("LLM-Aufruf")
    time.sleep(1.0)
    
    monitor.start_phase("Antwort-Formatierung")
    time.sleep(0.05)
    
    monitor.end_request()
    
    print(monitor.get_status_text())
    print("\n" + "="*40 + "\n")
    print(monitor.get_history_summary())
