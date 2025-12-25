"""
BA GUI Performance Panel - Stoppuhr und Phase-Anzeige

Integration in ba_minimal_gui.py oder ba1_0_v3_with_tools.py:

1. Import hinzufügen:
   from ba_gui_performance_panel import create_performance_panel, update_performance_display

2. In create_interface() nach dem Chatbot einfügen:
   with gr.Row():
       perf_display = create_performance_panel()

3. Bei send_btn.click() und msg_input.submit() hinzufügen:
   .then(fn=update_performance_display, outputs=[perf_display], every=0.5)
"""

import gradio as gr
import threading
import time
from typing import Optional

# Import Performance Monitor
try:
    from ba_performance_monitor import get_monitor, PerformanceMonitor
    MONITOR_AVAILABLE = True
except ImportError:
    MONITOR_AVAILABLE = False
    print("⚠️ Performance Monitor nicht verfügbar")


def create_performance_panel() -> gr.Column:
    """
    Erstelle Performance-Panel für Gradio GUI.
    
    Returns:
        gr.Column mit Stoppuhr und Phase-Anzeige
    """
    with gr.Column(scale=1, min_width=250) as panel:
        gr.Markdown("### ⏱️ Performance")
        
        # Stoppuhr
        stopwatch = gr.Textbox(
            value="⏸️ Bereit",
            label="Status",
            lines=8,
            max_lines=12,
            interactive=False,
            elem_id="ba_stopwatch"
        )
        
        # History Button
        with gr.Row():
            history_btn = gr.Button("📊 Historie", size="sm")
            reset_btn = gr.Button("🔄 Reset", size="sm")
        
        history_display = gr.Textbox(
            value="",
            label="Letzte Requests",
            lines=6,
            visible=False,
            interactive=False
        )
        
        # Event Handler
        def show_history():
            if MONITOR_AVAILABLE:
                monitor = get_monitor()
                return gr.update(value=monitor.get_history_summary(), visible=True)
            return gr.update(value="Monitor nicht verfügbar", visible=True)
        
        def reset_monitor():
            if MONITOR_AVAILABLE:
                monitor = get_monitor()
                monitor.reset()
                return gr.update(value="", visible=False)
            return gr.update(visible=False)
        
        history_btn.click(fn=show_history, outputs=[history_display])
        reset_btn.click(fn=reset_monitor, outputs=[history_display])
    
    return stopwatch


def update_performance_display() -> str:
    """
    Update-Funktion für Gradio Timer.
    
    Wird periodisch aufgerufen (every=0.5) während Chat aktiv ist.
    
    Returns:
        Formatierter Status-Text
    """
    if not MONITOR_AVAILABLE:
        return "⏸️ Monitor nicht verfügbar"
    
    monitor = get_monitor()
    return monitor.get_status_text()


def get_performance_status() -> dict:
    """
    Hole Performance-Status als Dict.
    
    Für programmatischen Zugriff.
    """
    if not MONITOR_AVAILABLE:
        return {'active': False, 'message': 'Monitor nicht verfügbar'}
    
    monitor = get_monitor()
    return monitor.get_status()


class PerformanceUpdater:
    """
    Background-Thread für kontinuierliche Updates.
    
    Alternative zu Gradio's every= Parameter.
    """
    
    def __init__(self, update_callback, interval: float = 0.5):
        self.callback = update_callback
        self.interval = interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
    
    def start(self):
        """Starte Update-Thread."""
        if self._running:
            return
        
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stoppe Update-Thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
    
    def _run(self):
        """Thread-Loop."""
        while self._running:
            try:
                status = update_performance_display()
                self.callback(status)
            except Exception as e:
                print(f"⚠️ Performance update error: {e}")
            
            time.sleep(self.interval)


# ═══════════════════════════════════════════════════════════
# INTEGRATION HELPER
# ═══════════════════════════════════════════════════════════

def wrap_chat_with_monitoring(original_chat_fn):
    """
    Wrapper für Chat-Funktion mit automatischem Monitoring.
    
    Verwendung:
        # In BA10.__init__():
        self.chat = wrap_chat_with_monitoring(self.chat)
    """
    def wrapped_chat(message: str, history: list, *args, **kwargs):
        if not MONITOR_AVAILABLE:
            yield from original_chat_fn(message, history, *args, **kwargs)
            return
        
        monitor = get_monitor()
        monitor.start_request(message)
        
        try:
            monitor.start_phase("Chat-Verarbeitung")
            
            for result in original_chat_fn(message, history, *args, **kwargs):
                yield result
            
            monitor.end_phase()
        finally:
            monitor.end_request()
    
    return wrapped_chat


# ═══════════════════════════════════════════════════════════
# PHASE MARKERS für manuelles Instrumentieren
# ═══════════════════════════════════════════════════════════

def mark_phase(name: str):
    """Starte eine neue Phase (für manuelles Tracking)."""
    if MONITOR_AVAILABLE:
        get_monitor().start_phase(name)


def end_phase(name: str = None):
    """Beende aktuelle Phase."""
    if MONITOR_AVAILABLE:
        get_monitor().end_phase(name)


# Test
if __name__ == "__main__":
    # Simpler Test ohne Gradio
    print("Performance Panel Test")
    print("=" * 40)
    
    if MONITOR_AVAILABLE:
        monitor = get_monitor()
        
        # Simuliere Request
        monitor.start_request("Test: Hallo BA!")
        monitor.start_phase("Validierung")
        time.sleep(0.2)
        monitor.start_phase("LLM-Aufruf")
        time.sleep(1.0)
        monitor.end_request()
        
        print(update_performance_display())
    else:
        print("Monitor nicht verfügbar")
