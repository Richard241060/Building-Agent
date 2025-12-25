"""
Demo Plugin - Erweitert mit allen Hook-Typen
Zeigt alle Plugin-Capabilities
"""
from plugin_system.plugin_base import PluginBase, PluginMetadata

class DemoPlugin(PluginBase):
    """
    Demo Plugin mit allen Hook-Implementierungen:
    - before_message: Modifiziert User-Input
    - after_message: Modifiziert LLM-Response  
    - on_event: Reagiert auf System-Events
    """
    
    def __init__(self):
        metadata = PluginMetadata(
            name="Demo Plugin Extended",
            version="1.1.0",
            description="Demonstriert alle Plugin-Hooks und Events",
            author="BA1.0",
            enabled=True,
            priority=100
        )
        super().__init__(metadata)
        self.message_count = 0
        self.event_log = []
    
    def initialize(self, context: dict) -> bool:
        """Initialize plugin"""
        try:
            self.logger = context.get('logger', print)
            self.logger("🟢 Demo Plugin Extended initialized")
            self.logger("   Available Hooks: before_message, after_message, on_event")
            self._initialized = True  # Mark as initialized
            return True
        except Exception as e:
            print(f"❌ Demo Plugin init error: {e}")
            self._initialized = False
            return False
    
    def before_message(self, message: str, context: dict) -> str:
        """
        HOOK: Wird VOR der LLM-Verarbeitung aufgerufen
        Kann die User-Message modifizieren/erweitern
        """
        self.message_count += 1
        
        # Demo: Füge Message-Counter hinzu (nur sichtbar für Debugging)
        if message.lower().startswith("test"):
            self.logger(f"🔵 Demo Plugin: Detected test message #{self.message_count}")
            # Könnte hier Message erweitern, z.B.:
            # return f"{message} [Processed by Demo Plugin]"
        
        return message  # Unverändert zurückgeben
    
    def after_message(self, response: str, context: dict) -> str:
        """
        HOOK: Wird NACH der LLM-Response aufgerufen
        Kann die Response modifizieren/erweitern
        """
        # Demo: Füge Signatur bei bestimmten Responses hinzu
        if "demo plugin" in response.lower() or "plugin test" in response.lower():
            self.logger(f"🟢 Demo Plugin: Adding signature to response")
            return f"{response}\n\n---\n*✨ Enhanced by Demo Plugin v1.1.0 | {self.message_count} messages processed*"
        
        return response  # Unverändert zurückgeben
    
    def on_event(self, event_name: str, event_data: dict, context: dict) -> None:
        """
        EVENT HANDLER: Reagiert auf System-Events
        Events: chat_started, chat_completed, tool_called, etc.
        """
        self.event_log.append({
            'event': event_name,
            'timestamp': event_data.get('timestamp', 'N/A')
        })
        
        if event_name == 'chat_started':
            message = event_data.get('message', '')
            self.logger(f"📨 Demo Plugin: Chat started - Message length: {len(message)} chars")
        
        elif event_name == 'chat_completed':
            response = event_data.get('response', '')
            self.logger(f"✅ Demo Plugin: Chat completed - Response length: {len(response)} chars")
        
        # Begrenze Event-Log auf letzte 100 Einträge
        if len(self.event_log) > 100:
            self.event_log = self.event_log[-100:]
    
    def shutdown(self) -> bool:
        """Cleanup on shutdown"""
        try:
            self.logger(f"👋 Demo Plugin shutting down...")
            self.logger(f"   Total messages processed: {self.message_count}")
            self.logger(f"   Total events logged: {len(self.event_log)}")
            self._initialized = False  # Mark as shutdown
            return True
        except Exception as e:
            print(f"❌ Demo Plugin shutdown error: {e}")
            return False
    
    def execute(self, *args, **kwargs) -> dict:
        """Execute plugin - returns statistics"""
        return self.get_stats()
    
    def get_stats(self) -> dict:
        """Get plugin statistics"""
        return {
            'messages_processed': self.message_count,
            'events_logged': len(self.event_log),
            'recent_events': self.event_log[-5:] if self.event_log else []
        }
