"""
BA Memory Integration - P3.2

Stellt Memory-Zugriff für alle Module bereit:
- Kontakt: Conversation Memory (Dialog-Kontext)
- Meister: Task Context (Working Memory)
- Arbeiter: Tool Results (Caching)
- Analyzer/Coder: Code Snippets (Long-term Memory)

Usage:
    from ba_components.services.memory_integration import MemoryMixin
    
    class MyModule(MemoryMixin):
        def __init__(self):
            self.init_memory()  # Automatischer Memory-Zugriff
            
        def process(self, user_input):
            # Conversation
            self.memory_add_message("user", user_input)
            
            # Working Memory
            self.memory_set("current_task", "analyze")
            
            # Long-term Memory
            relevant = self.memory_search("python function")
"""

from typing import Dict, Any, Optional, List, TYPE_CHECKING
from abc import ABC
import logging

if TYPE_CHECKING:
    from ba_components.services.memory_service import MemoryService

logger = logging.getLogger(__name__)


class MemoryMixin(ABC):
    """
    Mixin für Module die Memory-Zugriff brauchen.
    
    Bietet vereinfachte API für:
    - Conversation Memory
    - Working Memory  
    - Long-term Memory (semantische Suche)
    
    Usage:
        class Kontakt(MemoryMixin):
            def __init__(self):
                self.init_memory()
    """
    
    _memory_service: Optional['MemoryService'] = None
    _module_name: str = "unknown"
    
    def init_memory(
        self,
        module_name: Optional[str] = None,
        memory_service: Optional['MemoryService'] = None
    ) -> None:
        """
        Initialisiere Memory-Zugriff.
        
        Args:
            module_name: Name des Moduls (für Logging/Tagging)
            memory_service: Optional - eigene MemoryService Instanz
        """
        self._module_name = module_name or self.__class__.__name__
        
        if memory_service:
            self._memory_service = memory_service
        else:
            # Lazy import um zirkuläre Imports zu vermeiden
            from ba_components.services.memory_service import get_memory_service
            self._memory_service = get_memory_service()
        
        logger.debug(f"[{self._module_name}] Memory initialized")
    
    @property
    def memory(self) -> Optional['MemoryService']:
        """Direkter Zugriff auf MemoryService."""
        return self._memory_service
    
    def has_memory(self) -> bool:
        """Prüfe ob Memory verfügbar ist."""
        return self._memory_service is not None
    
    # ═══════════════════════════════════════════════════════════
    # CONVERSATION MEMORY
    # ═══════════════════════════════════════════════════════════
    
    def memory_add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Füge Nachricht zum Conversation Memory hinzu.
        
        Args:
            role: "user", "assistant", "system"
            content: Nachrichteninhalt
            metadata: Optionale Metadaten
            
        Returns:
            True wenn erfolgreich
        """
        if not self._memory_service:
            return False
        
        try:
            # Tag mit Modul-Name
            meta = metadata or {}
            meta['source_module'] = self._module_name
            
            self._memory_service.add_message(role, content, meta)
            return True
        except Exception as e:
            logger.error(f"[{self._module_name}] Failed to add message: {e}")
            return False
    
    def memory_get_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Hole Conversation History.
        
        Args:
            limit: Maximale Anzahl Nachrichten
            
        Returns:
            Liste von Message-Dicts
        """
        if not self._memory_service:
            return []
        
        return self._memory_service.get_conversation_history(limit)
    
    def memory_get_llm_context(self, max_tokens: int = 2000) -> List[Dict[str, str]]:
        """
        Hole Kontext für LLM-Aufruf.
        
        Args:
            max_tokens: Token-Limit
            
        Returns:
            Liste von {role, content} Dicts
        """
        if not self._memory_service:
            return []
        
        return self._memory_service.get_context_for_llm(max_tokens)
    
    # ═══════════════════════════════════════════════════════════
    # WORKING MEMORY
    # ═══════════════════════════════════════════════════════════
    
    def memory_set(self, key: str, value: Any, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Setze Working Memory Wert.
        
        Key wird automatisch mit Modul-Prefix versehen für Isolation.
        
        Args:
            key: Schlüssel
            value: Wert
            metadata: Optionale Metadaten
            
        Returns:
            True wenn erfolgreich
        """
        if not self._memory_service:
            return False
        
        try:
            # Prefix für Modul-Isolation
            prefixed_key = f"{self._module_name}:{key}"
            self._memory_service.set_working(prefixed_key, value, metadata)
            return True
        except Exception as e:
            logger.error(f"[{self._module_name}] Failed to set working memory: {e}")
            return False
    
    def memory_get(self, key: str, default: Any = None) -> Any:
        """
        Hole Working Memory Wert.
        
        Args:
            key: Schlüssel (ohne Modul-Prefix)
            default: Fallback
            
        Returns:
            Wert oder default
        """
        if not self._memory_service:
            return default
        
        prefixed_key = f"{self._module_name}:{key}"
        return self._memory_service.get_working(prefixed_key, default)
    
    def memory_has(self, key: str) -> bool:
        """Prüfe ob Key in Working Memory existiert."""
        if not self._memory_service:
            return False
        
        prefixed_key = f"{self._module_name}:{key}"
        return self._memory_service.has_working(prefixed_key)
    
    def memory_delete(self, key: str) -> bool:
        """Lösche Key aus Working Memory."""
        if not self._memory_service:
            return False
        
        prefixed_key = f"{self._module_name}:{key}"
        return self._memory_service.delete_working(prefixed_key)
    
    def memory_set_global(self, key: str, value: Any) -> bool:
        """
        Setze globalen Working Memory Wert (ohne Modul-Prefix).
        
        Für Daten die zwischen Modulen geteilt werden sollen.
        """
        if not self._memory_service:
            return False
        
        try:
            self._memory_service.set_working(key, value)
            return True
        except Exception as e:
            logger.error(f"[{self._module_name}] Failed to set global memory: {e}")
            return False
    
    def memory_get_global(self, key: str, default: Any = None) -> Any:
        """Hole globalen Working Memory Wert."""
        if not self._memory_service:
            return default
        
        return self._memory_service.get_working(key, default)
    
    # ═══════════════════════════════════════════════════════════
    # LONG-TERM MEMORY
    # ═══════════════════════════════════════════════════════════
    
    def memory_store(
        self,
        content: str,
        collection: Optional[str] = None,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """
        Speichere im Long-term Memory.
        
        Args:
            content: Zu speichernder Text
            collection: Collection (default: Modul-Name)
            title: Optionaler Titel
            metadata: Optionale Metadaten
            
        Returns:
            Document ID oder None
        """
        if not self._memory_service:
            return None
        
        try:
            # Default Collection = Modul-Name
            coll = collection or self._module_name.lower()
            
            # Tag mit Modul
            meta = metadata or {}
            meta['source_module'] = self._module_name
            
            return self._memory_service.store_fact(
                content=content,
                collection=coll,
                title=title,
                metadata=meta
            )
        except Exception as e:
            logger.error(f"[{self._module_name}] Failed to store in long-term memory: {e}")
            return None
    
    def memory_search(
        self,
        query: str,
        collection: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Suche im Long-term Memory.
        
        Args:
            query: Suchanfrage
            collection: Optional - nur in dieser Collection (default: Modul-Collection)
            top_k: Anzahl Ergebnisse
            
        Returns:
            Liste von Ergebnissen
        """
        if not self._memory_service:
            return []
        
        try:
            # Default: Suche in Modul-Collection
            coll = collection or self._module_name.lower()
            
            entries = self._memory_service.search_facts(
                query=query,
                collection=coll,
                top_k=top_k
            )
            
            return [e.to_dict() for e in entries]
        except Exception as e:
            logger.error(f"[{self._module_name}] Search failed: {e}")
            return []
    
    def memory_search_all(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Suche in ALLEN Collections.
        
        Args:
            query: Suchanfrage
            top_k: Anzahl Ergebnisse
            
        Returns:
            Liste von Ergebnissen
        """
        if not self._memory_service:
            return []
        
        try:
            entries = self._memory_service.search_facts(
                query=query,
                collection=None,  # Alle Collections
                top_k=top_k
            )
            
            return [e.to_dict() for e in entries]
        except Exception as e:
            logger.error(f"[{self._module_name}] Search all failed: {e}")
            return []
    
    # ═══════════════════════════════════════════════════════════
    # COMBINED CONTEXT
    # ═══════════════════════════════════════════════════════════
    
    def memory_get_context(
        self,
        include_conversation: bool = True,
        include_working: bool = True,
        query_for_facts: Optional[str] = None,
        max_conversation_tokens: int = 1500,
        max_facts: int = 3
    ) -> Dict[str, Any]:
        """
        Hole kombinierten Kontext für einen Task.
        
        Args:
            include_conversation: Conversation History
            include_working: Working Memory
            query_for_facts: Optional - Suche relevante Facts
            max_conversation_tokens: Token-Limit
            max_facts: Maximale Facts
            
        Returns:
            Combined Context Dict
        """
        if not self._memory_service:
            return {}
        
        return self._memory_service.get_full_context(
            include_conversation=include_conversation,
            include_working=include_working,
            include_relevant_facts=query_for_facts is not None,
            query=query_for_facts,
            max_conversation_tokens=max_conversation_tokens,
            max_facts=max_facts
        )


# ═════════════════════════════════════════════════════════════
# MODUL-SPEZIFISCHE MIXINS
# ═════════════════════════════════════════════════════════════

class KontaktMemoryMixin(MemoryMixin):
    """
    Memory-Mixin speziell für Kontakt.
    
    Fokus auf Conversation Memory.
    """
    
    def init_memory(self, memory_service=None):
        super().init_memory("Kontakt", memory_service)
    
    def add_user_message(self, content: str) -> bool:
        """Füge User-Nachricht hinzu."""
        return self.memory_add_message("user", content)
    
    def add_assistant_message(self, content: str) -> bool:
        """Füge Assistant-Nachricht hinzu."""
        return self.memory_add_message("assistant", content)
    
    def get_dialog_context(self, max_turns: int = 10) -> List[Dict[str, str]]:
        """Hole Dialog-Kontext für LLM."""
        return self.memory_get_llm_context(max_tokens=max_turns * 200)


class MeisterMemoryMixin(MemoryMixin):
    """
    Memory-Mixin speziell für Meister.
    
    Fokus auf Task Context (Working Memory).
    """
    
    def init_memory(self, memory_service=None):
        super().init_memory("Meister", memory_service)
    
    def set_current_task(self, task_id: str, task_data: Dict[str, Any]) -> bool:
        """Setze aktuelle Task-Daten."""
        self.memory_set_global("current_task_id", task_id)
        return self.memory_set("task_data", task_data)
    
    def get_current_task(self) -> Optional[Dict[str, Any]]:
        """Hole aktuelle Task-Daten."""
        return self.memory_get("task_data")
    
    def add_task_result(self, module: str, result: Any) -> bool:
        """Füge Modul-Ergebnis zum Task hinzu."""
        results = self.memory_get("task_results", {})
        results[module] = result
        return self.memory_set("task_results", results)
    
    def get_task_results(self) -> Dict[str, Any]:
        """Hole alle Task-Ergebnisse."""
        return self.memory_get("task_results", {})
    
    def clear_task(self) -> bool:
        """Lösche Task-Daten."""
        self.memory_delete("task_data")
        self.memory_delete("task_results")
        return True


class ArbeiterMemoryMixin(MemoryMixin):
    """
    Memory-Mixin speziell für Arbeiter.
    
    Fokus auf Tool Results Caching.
    """
    
    def init_memory(self, memory_service=None):
        super().init_memory("Arbeiter", memory_service)
    
    def cache_tool_result(self, tool_name: str, params_hash: str, result: Any) -> bool:
        """Cache Tool-Ergebnis."""
        cache_key = f"tool_cache:{tool_name}:{params_hash}"
        return self.memory_set(cache_key, result)
    
    def get_cached_result(self, tool_name: str, params_hash: str) -> Optional[Any]:
        """Hole gecachtes Tool-Ergebnis."""
        cache_key = f"tool_cache:{tool_name}:{params_hash}"
        return self.memory_get(cache_key)
    
    def store_tool_execution(self, tool_name: str, params: Dict, result: Any) -> Optional[str]:
        """Speichere Tool-Ausführung im Long-term Memory."""
        content = f"Tool: {tool_name}\nParams: {params}\nResult: {result}"
        return self.memory_store(
            content=content,
            collection="tool_executions",
            title=f"Execution: {tool_name}",
            metadata={"tool": tool_name, "params": params}
        )


class AnalyzerMemoryMixin(MemoryMixin):
    """
    Memory-Mixin speziell für Analyzer.
    
    Fokus auf Code Snippets im Long-term Memory.
    """
    
    def init_memory(self, memory_service=None):
        super().init_memory("Analyzer", memory_service)
    
    def store_analysis(self, file_path: str, analysis: Dict[str, Any]) -> Optional[str]:
        """Speichere Analyse-Ergebnis."""
        import json
        content = f"File: {file_path}\nAnalysis:\n{json.dumps(analysis, indent=2)}"
        return self.memory_store(
            content=content,
            collection="code_analysis",
            title=f"Analysis: {file_path}",
            metadata={"file": file_path, "type": "analysis"}
        )
    
    def search_similar_code(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Suche ähnlichen Code."""
        return self.memory_search(query, collection="code_analysis", top_k=top_k)
    
    def get_file_analysis(self, file_path: str) -> List[Dict[str, Any]]:
        """Hole Analysen für eine Datei."""
        return self.memory_search(file_path, collection="code_analysis", top_k=5)


class CoderMemoryMixin(MemoryMixin):
    """
    Memory-Mixin speziell für Coder.
    
    Fokus auf Code Snippets und Templates.
    """
    
    def init_memory(self, memory_service=None):
        super().init_memory("Coder", memory_service)
    
    def store_code_snippet(
        self,
        code: str,
        language: str,
        description: str,
        tags: Optional[List[str]] = None
    ) -> Optional[str]:
        """Speichere Code-Snippet."""
        content = f"Language: {language}\nDescription: {description}\n\n```{language}\n{code}\n```"
        return self.memory_store(
            content=content,
            collection="code_snippets",
            title=description,
            metadata={"language": language, "tags": tags or []}
        )
    
    def search_snippets(self, query: str, language: Optional[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
        """Suche Code-Snippets."""
        search_query = query
        if language:
            search_query = f"{language} {query}"
        return self.memory_search(search_query, collection="code_snippets", top_k=top_k)
    
    def store_generated_code(self, code: str, prompt: str, file_path: Optional[str] = None) -> Optional[str]:
        """Speichere generierten Code."""
        content = f"Prompt: {prompt}\nFile: {file_path or 'N/A'}\n\n{code}"
        return self.memory_store(
            content=content,
            collection="generated_code",
            title=f"Generated: {file_path or prompt[:50]}",
            metadata={"prompt": prompt, "file": file_path}
        )


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'MemoryMixin',
    'KontaktMemoryMixin',
    'MeisterMemoryMixin',
    'ArbeiterMemoryMixin',
    'AnalyzerMemoryMixin',
    'CoderMemoryMixin',
]
