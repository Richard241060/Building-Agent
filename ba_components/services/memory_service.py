"""
BA Memory Service - P3.1

Zentraler Memory-Service für alle Module mit drei Memory-Typen:
1. Conversation Memory - Kurzzeit, Dialog-Kontext
2. Working Memory - Pro Task, temporär  
3. Long-term Memory - Persistente Fakten (FAISS-basiert)

Integration:
- Nutzt ba_memory_v2.MemoryManager für Long-term Storage
- Thread-safe für Gradio Multi-Tab
- Metriken und Health-Checks

Usage:
    from ba_components.services import MemoryService
    
    memory = MemoryService(config, logger)
    memory.initialize(context)
    
    # Conversation Memory (letzte N Nachrichten)
    memory.add_message("user", "Hallo")
    memory.add_message("assistant", "Hi! Wie kann ich helfen?")
    history = memory.get_conversation_history(limit=10)
    
    # Working Memory (pro Task)
    memory.set_working("current_file", "main.py")
    file = memory.get_working("current_file")
    
    # Long-term Memory (semantische Suche)
    memory.store_fact("Python ist eine Programmiersprache", collection="facts")
    results = memory.search_facts("Was ist Python?", top_k=5)
"""

from typing import Dict, Any, Optional, List, Deque
from dataclasses import dataclass, field
from datetime import datetime
from collections import deque
from threading import RLock
from pathlib import Path
import logging
import sys

from ba_components.core import (
    Config,
    BALogger,
    PerformanceTracker,
)
from ba_components.core.threading import ThreadSafeSingleton

from .base_service import MetricsTrackingService, track_metrics

# Ensure ba_memory_v2 is in path
BA_ROOT = Path(__file__).parent.parent.parent  # E:\Building_Agent
BA_MEMORY_PATH = BA_ROOT / "ba_memory_v2"
if BA_MEMORY_PATH.exists() and str(BA_ROOT) not in sys.path:
    sys.path.insert(0, str(BA_ROOT))

# Optional: Import MemoryManager wenn verfügbar
try:
    from ba_memory_v2.core.memory_manager import MemoryManager
    from ba_memory_v2.core.config import Config as MemoryConfig
    MEMORY_MANAGER_AVAILABLE = True
except ImportError as e:
    MemoryManager = None
    MemoryConfig = None
    MEMORY_MANAGER_AVAILABLE = False
    logging.getLogger(__name__).warning(f"ba_memory_v2 import failed: {e}")


logger = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
# DATA TYPES
# ═════════════════════════════════════════════════════════════

@dataclass
class Message:
    """Eine Nachricht im Conversation Memory."""
    role: str  # "user", "assistant", "system"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'role': self.role,
            'content': self.content,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata,
        }


@dataclass 
class MemoryEntry:
    """Ein Eintrag im Long-term Memory."""
    doc_id: str
    content: str
    collection: str
    score: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'doc_id': self.doc_id,
            'content': self.content,
            'collection': self.collection,
            'score': round(self.score, 4),
            'metadata': self.metadata,
        }


# ═════════════════════════════════════════════════════════════
# CONVERSATION MEMORY
# ═════════════════════════════════════════════════════════════

class ConversationMemory:
    """
    Kurzzeit-Memory für Dialog-Kontext.
    
    Speichert die letzten N Nachrichten als Ring-Buffer.
    Thread-safe für parallele Zugriffe.
    """
    
    def __init__(self, max_messages: int = 50):
        """
        Initialize Conversation Memory.
        
        Args:
            max_messages: Maximale Anzahl Nachrichten (älteste werden entfernt)
        """
        self._max_messages = max_messages
        self._messages: Deque[Message] = deque(maxlen=max_messages)
        self._lock = RLock()
    
    def add(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Message:
        """
        Füge Nachricht hinzu.
        
        Args:
            role: "user", "assistant", "system"
            content: Nachrichteninhalt
            metadata: Optionale Metadaten
            
        Returns:
            Die erstellte Message
        """
        with self._lock:
            msg = Message(
                role=role,
                content=content,
                metadata=metadata or {}
            )
            self._messages.append(msg)
            return msg
    
    def get_history(self, limit: Optional[int] = None) -> List[Message]:
        """
        Hole Nachrichten-History.
        
        Args:
            limit: Maximale Anzahl (None = alle)
            
        Returns:
            Liste von Messages (älteste zuerst)
        """
        with self._lock:
            messages = list(self._messages)
            if limit:
                messages = messages[-limit:]
            return messages
    
    def get_context_window(self, max_tokens: int = 2000) -> List[Message]:
        """
        Hole Nachrichten für Context Window.
        
        Gibt so viele Nachrichten zurück wie in max_tokens passen.
        Schätzung: 1 Token ≈ 4 Zeichen.
        
        Args:
            max_tokens: Maximale Token-Anzahl
            
        Returns:
            Liste von Messages die ins Token-Limit passen
        """
        with self._lock:
            result = []
            total_chars = 0
            char_limit = max_tokens * 4  # Grobe Schätzung
            
            # Von hinten (neueste) nach vorne
            for msg in reversed(list(self._messages)):
                msg_chars = len(msg.content) + len(msg.role) + 10  # Overhead
                if total_chars + msg_chars > char_limit:
                    break
                result.insert(0, msg)
                total_chars += msg_chars
            
            return result
    
    def clear(self) -> int:
        """
        Lösche alle Nachrichten.
        
        Returns:
            Anzahl gelöschter Nachrichten
        """
        with self._lock:
            count = len(self._messages)
            self._messages.clear()
            return count
    
    def __len__(self) -> int:
        with self._lock:
            return len(self._messages)


# ═════════════════════════════════════════════════════════════
# WORKING MEMORY
# ═════════════════════════════════════════════════════════════

class WorkingMemory:
    """
    Temporäres Memory für den aktuellen Task.
    
    Key-Value Store der nach Task-Ende gelöscht wird.
    Ideal für: aktuelle Datei, aktuelles Projekt, Zwischenergebnisse.
    """
    
    def __init__(self):
        self._data: Dict[str, Any] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}
        self._lock = RLock()
    
    def set(self, key: str, value: Any, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Setze einen Wert.
        
        Args:
            key: Schlüssel
            value: Wert (beliebiger Typ)
            metadata: Optionale Metadaten
        """
        with self._lock:
            self._data[key] = value
            self._metadata[key] = {
                'set_at': datetime.now().isoformat(),
                **(metadata or {})
            }
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Hole einen Wert.
        
        Args:
            key: Schlüssel
            default: Fallback wenn nicht gefunden
            
        Returns:
            Wert oder default
        """
        with self._lock:
            return self._data.get(key, default)
    
    def has(self, key: str) -> bool:
        """Prüfe ob Schlüssel existiert."""
        with self._lock:
            return key in self._data
    
    def delete(self, key: str) -> bool:
        """
        Lösche einen Schlüssel.
        
        Returns:
            True wenn gelöscht, False wenn nicht gefunden
        """
        with self._lock:
            if key in self._data:
                del self._data[key]
                self._metadata.pop(key, None)
                return True
            return False
    
    def keys(self) -> List[str]:
        """Liste aller Schlüssel."""
        with self._lock:
            return list(self._data.keys())
    
    def items(self) -> List[tuple]:
        """Liste aller Key-Value-Paare."""
        with self._lock:
            return list(self._data.items())
    
    def clear(self) -> int:
        """
        Lösche alles.
        
        Returns:
            Anzahl gelöschter Einträge
        """
        with self._lock:
            count = len(self._data)
            self._data.clear()
            self._metadata.clear()
            return count
    
    def to_dict(self) -> Dict[str, Any]:
        """Export als Dictionary."""
        with self._lock:
            return {
                'data': dict(self._data),
                'metadata': dict(self._metadata),
            }
    
    def __len__(self) -> int:
        with self._lock:
            return len(self._data)


# ═════════════════════════════════════════════════════════════
# MEMORY SERVICE
# ═════════════════════════════════════════════════════════════

class MemoryService(MetricsTrackingService):
    """
    Zentraler Memory-Service für alle BA-Module.
    
    Kombiniert drei Memory-Typen:
    1. Conversation Memory - Dialog-Kontext
    2. Working Memory - Task-spezifisch
    3. Long-term Memory - Persistente Fakten (FAISS)
    
    Thread-safe Singleton für Gradio-Umgebung.
    """
    
    def __init__(
        self,
        config: Optional[Config] = None,
        ba_logger: Optional[BALogger] = None,
        max_conversation_messages: int = 50,
        auto_init_longterm: bool = True  # NEW: Auto-init Long-term Memory
    ):
        """
        Initialize Memory Service.
        
        Args:
            config: BA Configuration
            ba_logger: BA Logger
            max_conversation_messages: Max messages in conversation memory
            auto_init_longterm: Automatically initialize Long-term Memory (FAISS)
        """
        super().__init__("MemoryService")
        
        self._config = config
        self._ba_logger = ba_logger
        
        # Initialize Memory Types
        self._conversation = ConversationMemory(max_messages=max_conversation_messages)
        self._working = WorkingMemory()
        
        # Long-term Memory
        self._memory_manager: Optional[MemoryManager] = None
        self._memory_manager_available = MEMORY_MANAGER_AVAILABLE
        
        self._lock = RLock()
        
        # Auto-initialize Long-term Memory if available
        if auto_init_longterm and self._memory_manager_available:
            self._init_longterm_memory()
        
        logger.info(f"MemoryService created (Long-term: {self._memory_manager is not None})")
    
    def _init_longterm_memory(self) -> bool:
        """
        Initialize Long-term Memory (FAISS-based).
        
        Returns:
            True if successful
        """
        if not self._memory_manager_available:
            logger.info("MemoryManager not available - Long-term Memory disabled")
            return False
        
        if self._memory_manager is not None:
            logger.debug("Long-term Memory already initialized")
            return True
        
        try:
            memory_config = MemoryConfig() if MemoryConfig else None
            self._memory_manager = MemoryManager(config=memory_config)
            logger.info("Long-term Memory (FAISS) initialized successfully")
            return True
        except Exception as e:
            logger.warning(f"Could not initialize MemoryManager: {e}")
            self._memory_manager = None
            return False
    
    # ═══════════════════════════════════════════════════════════
    # LIFECYCLE
    # ═══════════════════════════════════════════════════════════
    
    def _do_initialize(self, context: Any) -> None:
        """Initialize Memory Service (called by base class)."""
        # Initialize Long-term Memory wenn noch nicht geschehen
        if self._memory_manager is None and self._memory_manager_available:
            self._init_longterm_memory()
    
    def _do_shutdown(self) -> None:
        """Shutdown Memory Service."""
        # Save and close MemoryManager
        if self._memory_manager:
            try:
                self._memory_manager.close()
                logger.info("MemoryManager closed")
            except Exception as e:
                logger.error(f"Error closing MemoryManager: {e}")
    
    def _perform_health_checks(self) -> Dict[str, bool]:
        """Perform health checks."""
        checks = super()._perform_health_checks()
        
        checks['conversation_memory'] = len(self._conversation) >= 0
        checks['working_memory'] = len(self._working) >= 0
        checks['longterm_memory'] = (
            self._memory_manager is not None if self._memory_manager_available 
            else True  # OK wenn nicht verfügbar
        )
        
        return checks
    
    # ═══════════════════════════════════════════════════════════
    # CONVERSATION MEMORY API
    # ═══════════════════════════════════════════════════════════
    
    @track_metrics
    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Message:
        """
        Füge Nachricht zum Conversation Memory hinzu.
        
        Args:
            role: "user", "assistant", "system"
            content: Nachrichteninhalt
            metadata: Optionale Metadaten
            
        Returns:
            Die erstellte Message
        """
        return self._conversation.add(role, content, metadata)
    
    def get_conversation_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Hole Conversation History.
        
        Args:
            limit: Maximale Anzahl Nachrichten
            
        Returns:
            Liste von Message-Dicts
        """
        messages = self._conversation.get_history(limit)
        return [m.to_dict() for m in messages]
    
    def get_context_for_llm(self, max_tokens: int = 2000) -> List[Dict[str, str]]:
        """
        Hole Kontext für LLM-Aufruf.
        
        Gibt Nachrichten im LLM-Format zurück (role, content).
        
        Args:
            max_tokens: Maximale Token-Anzahl
            
        Returns:
            Liste von {role, content} Dicts
        """
        messages = self._conversation.get_context_window(max_tokens)
        return [{'role': m.role, 'content': m.content} for m in messages]
    
    def clear_conversation(self) -> int:
        """
        Lösche Conversation Memory.
        
        Returns:
            Anzahl gelöschter Nachrichten
        """
        return self._conversation.clear()
    
    # ═══════════════════════════════════════════════════════════
    # WORKING MEMORY API
    # ═══════════════════════════════════════════════════════════
    
    def set_working(self, key: str, value: Any, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Setze Working Memory Wert.
        
        Args:
            key: Schlüssel (z.B. "current_file", "project_root")
            value: Wert
            metadata: Optionale Metadaten
        """
        self._working.set(key, value, metadata)
    
    def get_working(self, key: str, default: Any = None) -> Any:
        """
        Hole Working Memory Wert.
        
        Args:
            key: Schlüssel
            default: Fallback
            
        Returns:
            Wert oder default
        """
        return self._working.get(key, default)
    
    def has_working(self, key: str) -> bool:
        """Prüfe ob Key in Working Memory existiert."""
        return self._working.has(key)
    
    def delete_working(self, key: str) -> bool:
        """Lösche Key aus Working Memory."""
        return self._working.delete(key)
    
    def get_working_keys(self) -> List[str]:
        """Liste aller Working Memory Keys."""
        return self._working.keys()
    
    def clear_working(self) -> int:
        """
        Lösche Working Memory.
        
        Returns:
            Anzahl gelöschter Einträge
        """
        return self._working.clear()
    
    def get_working_snapshot(self) -> Dict[str, Any]:
        """Snapshot des Working Memory."""
        return self._working.to_dict()
    
    # ═══════════════════════════════════════════════════════════
    # LONG-TERM MEMORY API
    # ═══════════════════════════════════════════════════════════
    
    @track_metrics
    def store_fact(
        self,
        content: str,
        collection: str = "facts",
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Speichere Fakt im Long-term Memory.
        
        Args:
            content: Der zu speichernde Text
            collection: Collection-Name (default: "facts")
            title: Optionaler Titel
            metadata: Optionale Metadaten
            
        Returns:
            Document ID oder None wenn nicht verfügbar
        """
        if not self._memory_manager:
            logger.warning("Long-term Memory not available")
            return None
        
        try:
            doc_id = self._memory_manager.add_document(
                content=content,
                collection=collection,
                title=title,
                metadata=metadata
            )
            logger.debug(f"Stored fact {doc_id} in collection {collection}")
            return doc_id
        except Exception as e:
            logger.error(f"Failed to store fact: {e}")
            return None
    
    @track_metrics
    def search_facts(
        self,
        query: str,
        collection: Optional[str] = None,
        top_k: int = 5
    ) -> List[MemoryEntry]:
        """
        Suche Fakten im Long-term Memory.
        
        Args:
            query: Suchanfrage
            collection: Optional - nur in dieser Collection suchen
            top_k: Anzahl Ergebnisse
            
        Returns:
            Liste von MemoryEntry
        """
        if not self._memory_manager:
            logger.warning("Long-term Memory not available")
            return []
        
        try:
            results = self._memory_manager.search(
                query=query,
                collection=collection,
                top_k=top_k
            )
            
            entries = []
            for r in results:
                entry = MemoryEntry(
                    doc_id=r.get('doc_id', ''),
                    content=r.get('content', r.get('chunk_content', '')),
                    collection=r.get('collection', ''),
                    score=r.get('score', 0.0),
                    metadata=r.get('metadata', {})
                )
                entries.append(entry)
            
            return entries
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def get_fact(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Hole Fakt per ID.
        
        Args:
            doc_id: Document ID
            
        Returns:
            Document Dict oder None
        """
        if not self._memory_manager:
            return None
        
        try:
            return self._memory_manager.get_document(doc_id)
        except Exception as e:
            logger.error(f"Failed to get document {doc_id}: {e}")
            return None
    
    def delete_fact(self, doc_id: str) -> bool:
        """
        Lösche Fakt.
        
        Args:
            doc_id: Document ID
            
        Returns:
            True wenn gelöscht
        """
        if not self._memory_manager:
            return False
        
        try:
            return self._memory_manager.delete_document(doc_id)
        except Exception as e:
            logger.error(f"Failed to delete document {doc_id}: {e}")
            return False
    
    def list_collections(self) -> List[str]:
        """Liste aller Collections im Long-term Memory."""
        if not self._memory_manager:
            return []
        
        try:
            return self._memory_manager.get_collections()
        except Exception as e:
            logger.error(f"Failed to list collections: {e}")
            return []
    
    # ═══════════════════════════════════════════════════════════
    # COMBINED API
    # ═══════════════════════════════════════════════════════════
    
    def get_full_context(
        self,
        include_conversation: bool = True,
        include_working: bool = True,
        include_relevant_facts: bool = False,
        query: Optional[str] = None,
        max_conversation_tokens: int = 1500,
        max_facts: int = 3
    ) -> Dict[str, Any]:
        """
        Hole vollständigen Kontext für einen Task.
        
        Kombiniert alle Memory-Typen für LLM-Kontext.
        
        Args:
            include_conversation: Conversation History einschließen
            include_working: Working Memory einschließen
            include_relevant_facts: Relevante Facts suchen
            query: Suchanfrage für Facts
            max_conversation_tokens: Token-Limit für Conversation
            max_facts: Maximale Anzahl Facts
            
        Returns:
            Combined Context Dict
        """
        context = {
            'timestamp': datetime.now().isoformat(),
        }
        
        if include_conversation:
            context['conversation'] = self.get_context_for_llm(max_conversation_tokens)
        
        if include_working:
            context['working'] = self._working.to_dict()['data']
        
        if include_relevant_facts and query:
            facts = self.search_facts(query, top_k=max_facts)
            context['relevant_facts'] = [f.to_dict() for f in facts]
        
        return context
    
    # ═══════════════════════════════════════════════════════════
    # STATISTICS
    # ═══════════════════════════════════════════════════════════
    
    def get_stats(self) -> Dict[str, Any]:
        """Hole Memory-Statistiken."""
        stats = {
            'conversation_messages': len(self._conversation),
            'working_memory_keys': len(self._working),
            'longterm_available': self._memory_manager is not None,
        }
        
        if self._memory_manager:
            try:
                health = self._memory_manager.health_check()
                stats['longterm_health'] = health
                stats['longterm_collections'] = self.list_collections()
            except Exception as e:
                stats['longterm_error'] = str(e)
        
        # Service Metrics
        stats['service_metrics'] = self.get_metrics()
        
        return stats


# ═════════════════════════════════════════════════════════════
# SINGLETON FACTORY
# ═════════════════════════════════════════════════════════════

_memory_service_instance: Optional[MemoryService] = None
_memory_service_lock = RLock()


def get_memory_service(
    config: Optional[Config] = None,
    ba_logger: Optional[BALogger] = None
) -> MemoryService:
    """
    Get global MemoryService instance (Singleton).
    
    Args:
        config: Optional config (nur beim ersten Aufruf relevant)
        ba_logger: Optional logger (nur beim ersten Aufruf relevant)
        
    Returns:
        MemoryService Singleton
    """
    global _memory_service_instance
    
    with _memory_service_lock:
        if _memory_service_instance is None:
            _memory_service_instance = MemoryService(
                config=config,
                ba_logger=ba_logger
            )
        
        return _memory_service_instance


def reset_memory_service() -> None:
    """Reset the global MemoryService (für Tests)."""
    global _memory_service_instance
    
    with _memory_service_lock:
        if _memory_service_instance:
            try:
                _memory_service_instance.shutdown()
            except:
                pass
        _memory_service_instance = None


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'Message',
    'MemoryEntry',
    'ConversationMemory',
    'WorkingMemory',
    'MemoryService',
    'get_memory_service',
    'reset_memory_service',
    'MEMORY_MANAGER_AVAILABLE',
]
