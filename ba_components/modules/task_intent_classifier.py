"""
BA Meister - Task Intent Classifier

LLM-basierte Task-Klassifikation für natürlichsprachliche Anfragen.
Ersetzt die keyword-basierte Klassifikation im TaskClassifier.

Architektur:
    User Input
        ↓
    TaskIntentClassifier (LLM, ~10s)
        ↓
    TaskClassification
        - intent: analyze|generate|refactor|execute|dialog|search|memory
        - target: analyzer|coder|arbeiter|kontakt
        - suggested_tools: Optional[List[str]]

WP 2.1
"""

import json
import logging
import time
import hashlib
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from enum import Enum
from functools import lru_cache


# ═════════════════════════════════════════════════════════════
# ENUMS & DATA CLASSES
# ═════════════════════════════════════════════════════════════

class TaskIntent(Enum):
    """Intent der User-Anfrage."""
    ANALYZE = "analyze"       # Code analysieren, prüfen, reviewen
    GENERATE = "generate"     # Code/Funktion erstellen
    REFACTOR = "refactor"     # Code verbessern, optimieren
    EXECUTE = "execute"       # Skript/Test ausführen, Datei lesen
    DIALOG = "dialog"         # Frage, Erklärung, Hilfe
    SEARCH = "search"         # Web-Suche, aktuelle Infos
    MEMORY = "memory"         # Merken, Erinnern
    UNKNOWN = "unknown"       # Nicht klassifizierbar


class TargetModule(Enum):
    """Ziel-Modul für die Anfrage."""
    ANALYZER = "analyzer"     # Code-Analyse
    CODER = "coder"           # Code-Generierung
    ARBEITER = "arbeiter"     # Tool-Ausführung
    KONTAKT = "kontakt"       # Dialog, Erklärungen
    MEISTER = "meister"       # Komplexe Multi-Step Tasks


@dataclass
class TaskClassification:
    """Ergebnis der Task-Klassifikation."""
    intent: TaskIntent
    target: TargetModule
    confidence: float
    reasoning: str
    requires_tools: bool = False
    suggested_tools: List[str] = field(default_factory=list)
    is_multi_step: bool = False
    classification_time_ms: float = 0.0
    cache_hit: bool = False
    needs_clarification: bool = False
    clarification_options: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'intent': self.intent.value,
            'target': self.target.value,
            'confidence': round(self.confidence, 3),
            'reasoning': self.reasoning,
            'requires_tools': self.requires_tools,
            'suggested_tools': self.suggested_tools,
            'is_multi_step': self.is_multi_step,
            'classification_time_ms': round(self.classification_time_ms, 2),
            'cache_hit': self.cache_hit,
            'needs_clarification': self.needs_clarification,
            'clarification_options': self.clarification_options,
        }


# ═════════════════════════════════════════════════════════════
# CONFIGURATION
# ═════════════════════════════════════════════════════════════

@dataclass
class TaskClassifierConfig:
    """Konfiguration fuer den TaskIntentClassifier."""
    model: str = "qwen2.5:7b"  # Bewaehrtes Modell
    temperature: float = 0.1
    max_tokens: int = 200
    timeout: float = 30.0
    cache_enabled: bool = True
    cache_max_size: int = 1000
    confidence_threshold: float = 0.85  # Unter diesem Wert → Rueckfrage
    # WP 4.1: Semantic Cache
    semantic_cache_enabled: bool = True
    semantic_similarity_threshold: float = 0.85  # Optimiert nach Tests
    # WP 4.2: Fast-Path
    fast_path_enabled: bool = True


# ═════════════════════════════════════════════════════════════
# TASK INTENT CLASSIFIER
# ═════════════════════════════════════════════════════════════

class TaskIntentClassifier:
    """
    LLM-basierte Task-Klassifikation.
    
    Erkennt:
    - Intent (was will der User?)
    - Target (welches Modul soll es bearbeiten?)
    - Tools (werden externe Tools benötigt?)
    
    Latenz: ~10s (mit Cache ~5ms bei Hit)
    """
    
    CLASSIFICATION_PROMPT = '''Klassifiziere diese Anfrage.

ANFRAGE: "{user_input}"

INTENT (was will der User?):
- analyze = Code analysieren, prüfen, Bug suchen, reviewen, "schau dir an"
- generate = Code/Funktion/Klasse NEU erstellen, schreiben, bauen
- refactor = BESTEHENDEN Code verbessern, optimieren, aufräumen
- execute = Skript starten, Test ausführen, Datei lesen/schreiben/auflisten
- dialog = Frage beantworten, erklären, Hilfe, Begruessung, "was ist", "wer ist", persoenliche Fragen ("kennst du mich", "wer bin ich", "erinnerst du dich an mich")
- search = Web-Suche, aktuelle Infos, News, "was gibt es Neues"
- memory = MERKEN ("merk dir", "speicher") oder ERINNERN ("was weisst du ueber X", "was habe ich dir gesagt")

TARGET (wer soll es bearbeiten?):
- analyzer = fuer analyze
- coder = fuer generate, refactor
- arbeiter = fuer execute, search, memory
- kontakt = fuer dialog

WICHTIG:
- "kennst du mich" / "wer bin ich" / "erinnerst du dich" = IMMER dialog + kontakt (0.95)
- "merk dir" / "erinner" / "was weisst du ueber X" = memory + arbeiter
- "mach mir was das X kann" = generate + coder (neuen Code erstellen)
- "schau dir das an" ohne Kontext = dialog + kontakt
- Begruessungen und persoenliche Fragen = dialog + kontakt (0.95)

Antworte NUR mit JSON:
{{"intent":"...","target":"...","requires_tools":true|false,"suggested_tools":[],"reasoning":"Kurz","confidence":0.5-1.0}}

CONFIDENCE-REGELN:
- 0.95 = Begruessungen, persoenliche Fragen, klare Dialog-Anfragen
- 0.9+ = Sehr eindeutig (klare Keywords wie "analysiere", "erstelle Funktion")
- 0.7-0.9 = Wahrscheinlich richtig
- 0.5-0.7 = Unsicher, mehrere Interpretationen moeglich
- <0.5 = Sehr unklar'''

    def __init__(
        self,
        config: Optional[TaskClassifierConfig] = None,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialisiere TaskIntentClassifier.
        
        Args:
            config: Konfiguration (optional, nutzt Defaults)
            logger: Logger-Instanz
        """
        self.config = config or TaskClassifierConfig()
        self._logger = logger or logging.getLogger(__name__)
        self._cache: Dict[str, TaskClassification] = {}
        self._stats = {
            'total_calls': 0,
            'cache_hits': 0,
            'semantic_cache_hits': 0,  # WP 4.1
            'fast_path_hits': 0,       # WP 4.2
            'llm_calls': 0,
            'errors': 0,
            'total_latency_ms': 0.0,
        }
        
        # WP 4.1: Semantic Cache mit Embeddings
        self._semantic_cache: List[tuple] = []  # [(embedding, key, result), ...]
        self._embedder = None
        if self.config.semantic_cache_enabled:
            self._init_embedder()
    
    def _init_embedder(self):
        """Initialisiere Embedder fuer Semantic Cache (lazy load)."""
        try:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer('all-MiniLM-L6-v2')  # Schneller als MPNet
            self._logger.info("Semantic Cache: Embedder initialisiert (all-MiniLM-L6-v2)")
        except Exception as e:
            self._logger.warning(f"Semantic Cache deaktiviert: {e}")
            self.config.semantic_cache_enabled = False
    
    def classify(self, user_input: str) -> TaskClassification:
        """
        Klassifiziere eine Benutzeranfrage.
        
        Reihenfolge (WP 4):
        1. Fast-Path: Einfache Muster ohne LLM
        2. Exact Cache: MD5-Hash Match
        3. Semantic Cache: Embedding-Aehnlichkeit >0.92
        4. LLM-Klassifikation: Vollstaendige Analyse
        
        Args:
            user_input: Die Benutzeranfrage
            
        Returns:
            TaskClassification mit Intent, Target, etc.
        """
        start_time = time.time()
        self._stats['total_calls'] += 1
        
        # WP 4.2: Fast-Path fuer einfache Muster (kein LLM noetig)
        if self.config.fast_path_enabled:
            fast_result = self._try_fast_path(user_input)
            if fast_result:
                self._stats['fast_path_hits'] += 1
                fast_result.classification_time_ms = (time.time() - start_time) * 1000
                self._stats['total_latency_ms'] += fast_result.classification_time_ms
                return fast_result
        
        # Exact Cache-Check (MD5)
        cache_key = self._get_cache_key(user_input)
        if self.config.cache_enabled and cache_key in self._cache:
            self._stats['cache_hits'] += 1
            result = self._cache[cache_key]
            result.cache_hit = True
            result.classification_time_ms = (time.time() - start_time) * 1000
            return result
        
        # WP 4.1: Semantic Cache-Check
        if self.config.semantic_cache_enabled and self._embedder:
            semantic_result = self._try_semantic_cache(user_input)
            if semantic_result:
                self._stats['semantic_cache_hits'] += 1
                semantic_result.cache_hit = True
                semantic_result.classification_time_ms = (time.time() - start_time) * 1000
                self._stats['total_latency_ms'] += semantic_result.classification_time_ms
                return semantic_result
        
        # LLM-Klassifikation
        try:
            result = self._classify_with_llm(user_input)
            self._stats['llm_calls'] += 1
        except Exception as e:
            self._logger.error(f"LLM task classification failed: {e}")
            self._stats['errors'] += 1
            result = self._fallback_classification(user_input, str(e))
        
        # Timing
        result.classification_time_ms = (time.time() - start_time) * 1000
        self._stats['total_latency_ms'] += result.classification_time_ms
        
        # Pruefe ob Rueckfrage noetig (NICHT bei dialog-Intent!)
        if result.confidence < self.config.confidence_threshold and result.intent != TaskIntent.DIALOG:
            result = self._add_clarification_options(result, user_input)
        
        # Cache speichern (Exact + Semantic)
        if self.config.cache_enabled:
            self._cache[cache_key] = result
            self._evict_cache_if_needed()
        
        # Semantic Cache speichern
        if self.config.semantic_cache_enabled and self._embedder:
            self._add_to_semantic_cache(user_input, cache_key, result)
        
        return result
    
    def _try_fast_path(self, user_input: str) -> Optional[TaskClassification]:
        """
        WP 4.2: Fast-Path fuer eindeutige Muster.
        
        Erkennt Muster die KEINEN LLM-Call brauchen:
        - Begruessungen: Hallo, Hi, Hey, Moin
        - Persoenliche Fragen: Kennst du mich, Wer bin ich
        - Klare Code-Keywords: Analysiere, Erstelle Funktion
        
        Returns:
            TaskClassification oder None wenn kein Fast-Path
        """
        user_lower = user_input.lower().strip()
        
        # Begruessungen (0.98 confidence)
        greetings = ['hallo', 'hi', 'hey', 'moin', 'guten tag', 'guten morgen', 'guten abend']
        if user_lower in greetings or any(user_lower.startswith(g + ' ') for g in greetings[:3]):
            return TaskClassification(
                intent=TaskIntent.DIALOG,
                target=TargetModule.KONTAKT,
                confidence=0.98,
                reasoning="Fast-Path: Begruessung erkannt",
            )
        
        # Persoenliche Fragen (0.95 confidence)
        personal_patterns = [
            'kennst du mich', 'wer bin ich', 'erinnerst du dich',
            'weisst du wer ich bin', 'wie heisse ich'
        ]
        if any(p in user_lower for p in personal_patterns):
            return TaskClassification(
                intent=TaskIntent.DIALOG,
                target=TargetModule.KONTAKT,
                confidence=0.95,
                reasoning="Fast-Path: Persoenliche Frage erkannt",
            )
        
        # Klare Analyse-Keywords (0.92 confidence)
        if user_lower.startswith('analysiere ') or user_lower.startswith('pruefe '):
            return TaskClassification(
                intent=TaskIntent.ANALYZE,
                target=TargetModule.ANALYZER,
                confidence=0.92,
                reasoning="Fast-Path: Analyse-Keyword erkannt",
            )
        
        # Klare Generierungs-Keywords (0.92 confidence)
        gen_starts = ['erstelle eine funktion', 'schreibe eine funktion', 
                      'erstelle eine klasse', 'schreibe code']
        if any(user_lower.startswith(g) for g in gen_starts):
            return TaskClassification(
                intent=TaskIntent.GENERATE,
                target=TargetModule.CODER,
                confidence=0.92,
                reasoning="Fast-Path: Generierungs-Keyword erkannt",
            )
        
        # Klare Web-Suche (0.90 confidence)
        if user_lower.startswith('suche im web') or user_lower.startswith('google '):
            return TaskClassification(
                intent=TaskIntent.SEARCH,
                target=TargetModule.ARBEITER,
                confidence=0.90,
                reasoning="Fast-Path: Web-Suche erkannt",
                requires_tools=True,
                suggested_tools=['search_web'],
            )
        
        return None  # Kein Fast-Path moeglich
    
    def _try_semantic_cache(self, user_input: str) -> Optional[TaskClassification]:
        """
        WP 4.1: Semantic Cache Lookup.
        
        Berechnet Embedding und sucht nach aehnlichen Anfragen.
        
        Returns:
            TaskClassification bei Match (similarity >0.92), sonst None
        """
        if not self._semantic_cache:
            return None
        
        try:
            import numpy as np
            
            # Embedding berechnen
            query_embedding = self._embedder.encode(user_input, convert_to_numpy=True)
            
            # Aehnlichkeitssuche
            best_similarity = 0.0
            best_result = None
            
            for cached_embedding, cached_key, cached_result in self._semantic_cache:
                similarity = np.dot(query_embedding, cached_embedding) / (
                    np.linalg.norm(query_embedding) * np.linalg.norm(cached_embedding)
                )
                
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_result = cached_result
            
            # Threshold Check
            if best_similarity >= self.config.semantic_similarity_threshold:
                self._logger.debug(f"Semantic Cache Hit: similarity={best_similarity:.3f}")
                return best_result
            
        except Exception as e:
            self._logger.warning(f"Semantic cache lookup failed: {e}")
        
        return None
    
    def _add_to_semantic_cache(self, user_input: str, cache_key: str, result: TaskClassification):
        """Fuege Eintrag zum Semantic Cache hinzu."""
        try:
            embedding = self._embedder.encode(user_input, convert_to_numpy=True)
            self._semantic_cache.append((embedding, cache_key, result))
            
            # Cache-Groesse begrenzen
            if len(self._semantic_cache) > self.config.cache_max_size:
                self._semantic_cache = self._semantic_cache[-self.config.cache_max_size:]
                
        except Exception as e:
            self._logger.warning(f"Failed to add to semantic cache: {e}")
    
    def _classify_with_llm(self, user_input: str) -> TaskClassification:
        """Führe LLM-basierte Klassifikation durch."""
        import requests
        
        prompt = self.CLASSIFICATION_PROMPT.format(user_input=user_input)
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": self.config.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens,
                }
            },
            timeout=self.config.timeout
        )
        response.raise_for_status()
        
        raw_response = response.json().get('response', '')
        return self._parse_response(raw_response, user_input)
    
    def _parse_response(self, response: str, user_input: str) -> TaskClassification:
        """Parse LLM-Antwort zu TaskClassification."""
        import re
        
        try:
            # JSON extrahieren
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            # Intent parsen
            intent_str = data.get('intent', 'dialog').lower()
            try:
                intent = TaskIntent(intent_str)
            except ValueError:
                intent = TaskIntent.DIALOG
            
            # Target parsen
            target_str = data.get('target', 'kontakt').lower()
            try:
                target = TargetModule(target_str)
            except ValueError:
                target = TargetModule.KONTAKT
            
            return TaskClassification(
                intent=intent,
                target=target,
                confidence=float(data.get('confidence', 0.8)),
                reasoning=data.get('reasoning', ''),
                requires_tools=bool(data.get('requires_tools', False)),
                suggested_tools=data.get('suggested_tools', []),
                is_multi_step=False,
            )
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self._logger.warning(f"Failed to parse LLM response: {e}")
            return self._fallback_classification(user_input, f"Parse error: {e}")
    
    def _extract_json(self, response: str) -> str:
        """Extrahiere JSON aus LLM-Antwort - robust gegen eingestreuten Text."""
        import re
        
        response = response.strip()
        
        # Entferne Markdown Code-Blöcke
        if response.startswith('```json'):
            response = response[7:]
        elif response.startswith('```'):
            response = response[3:]
        if response.endswith('```'):
            response = response[:-3]
        
        # Finde JSON-Objekt
        start = response.find('{')
        end = response.rfind('}') + 1
        
        if start < 0 or end <= start:
            return response
        
        json_str = response[start:end]
        
        # Versuche direktes Parsing
        try:
            json.loads(json_str)
            return json_str
        except json.JSONDecodeError:
            pass
        
        # Robustes Extraction via Regex
        fields = {}
        
        # intent
        match = re.search(r'"intent"\s*:\s*"(analyze|generate|refactor|execute|dialog|search|memory|unknown)"', json_str)
        if match:
            fields['intent'] = match.group(1)
        
        # target
        match = re.search(r'"target"\s*:\s*"(analyzer|coder|arbeiter|kontakt|meister)"', json_str)
        if match:
            fields['target'] = match.group(1)
        
        # requires_tools
        match = re.search(r'"requires_tools"\s*:\s*(true|false)', json_str, re.IGNORECASE)
        if match:
            fields['requires_tools'] = match.group(1).lower() == 'true'
        
        # confidence
        match = re.search(r'"confidence"\s*:\s*([0-9.]+)', json_str)
        if match:
            try:
                fields['confidence'] = float(match.group(1))
            except ValueError:
                fields['confidence'] = 0.8
        
        # reasoning
        match = re.search(r'"reasoning"\s*:\s*"([^"]+)"', json_str)
        if match:
            fields['reasoning'] = match.group(1)
        
        # suggested_tools - simple extraction
        match = re.search(r'"suggested_tools"\s*:\s*\[(.*?)\]', json_str)
        if match:
            tools_str = match.group(1)
            tools = re.findall(r'"([^"]+)"', tools_str)
            fields['suggested_tools'] = tools
        
        if fields:
            return json.dumps(fields)
        
        return json_str
    
    def _fallback_classification(
        self,
        user_input: str,
        error_reason: str
    ) -> TaskClassification:
        """
        Keyword-basierter Fallback bei LLM-Fehlern.
        """
        user_lower = user_input.lower()
        
        # Analyze keywords
        if any(kw in user_lower for kw in ['analys', 'prüf', 'check', 'review', 'bug']):
            return TaskClassification(
                intent=TaskIntent.ANALYZE,
                target=TargetModule.ANALYZER,
                confidence=0.6,
                reasoning=f"Fallback: Analyse-Keyword erkannt. {error_reason}",
            )
        
        # Generate keywords
        if any(kw in user_lower for kw in ['erstell', 'schreib', 'generi', 'create', 'make', 'bau']):
            return TaskClassification(
                intent=TaskIntent.GENERATE,
                target=TargetModule.CODER,
                confidence=0.6,
                reasoning=f"Fallback: Generierungs-Keyword erkannt. {error_reason}",
            )
        
        # Refactor keywords
        if any(kw in user_lower for kw in ['refactor', 'verbesser', 'optimier', 'clean']):
            return TaskClassification(
                intent=TaskIntent.REFACTOR,
                target=TargetModule.CODER,
                confidence=0.6,
                reasoning=f"Fallback: Refactoring-Keyword erkannt. {error_reason}",
            )
        
        # Execute keywords
        if any(kw in user_lower for kw in ['führ', 'start', 'run', 'execut', 'test', 'lies', 'zeig']):
            return TaskClassification(
                intent=TaskIntent.EXECUTE,
                target=TargetModule.ARBEITER,
                confidence=0.6,
                reasoning=f"Fallback: Ausführungs-Keyword erkannt. {error_reason}",
                requires_tools=True,
            )
        
        # Search keywords
        if any(kw in user_lower for kw in ['such', 'search', 'web', 'internet', 'news', 'aktuell']):
            return TaskClassification(
                intent=TaskIntent.SEARCH,
                target=TargetModule.ARBEITER,
                confidence=0.6,
                reasoning=f"Fallback: Such-Keyword erkannt. {error_reason}",
                requires_tools=True,
                suggested_tools=['web_search'],
            )
        
        # Memory keywords
        if any(kw in user_lower for kw in ['merk', 'erinner', 'remember', 'recall', 'weiß']):
            return TaskClassification(
                intent=TaskIntent.MEMORY,
                target=TargetModule.ARBEITER,
                confidence=0.6,
                reasoning=f"Fallback: Memory-Keyword erkannt. {error_reason}",
                requires_tools=True,
                suggested_tools=['ba_remember', 'ba_recall'],
            )
        
        # Default: Dialog
        return TaskClassification(
            intent=TaskIntent.DIALOG,
            target=TargetModule.KONTAKT,
            confidence=0.5,
            reasoning=f"Fallback: Kein spezifisches Keyword, default Dialog. {error_reason}",
        )
    
    def _get_cache_key(self, user_input: str) -> str:
        """Generiere Cache-Key für Input."""
        normalized = user_input.lower().strip()
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def _add_clarification_options(
        self,
        result: TaskClassification,
        user_input: str
    ) -> TaskClassification:
        """
        Füge Rückfrage-Optionen hinzu wenn Confidence zu niedrig.
        
        Der Kontakt kann diese Optionen nutzen, um den User
        gezielt nach seiner Absicht zu fragen.
        """
        result.needs_clarification = True
        result.target = TargetModule.KONTAKT  # Immer über Kontakt
        
        # Generiere kontextbezogene Optionen
        options = []
        user_lower = user_input.lower()
        
        # Mehrdeutige Fälle erkennen
        if 'mach' in user_lower or 'erstell' in user_lower:
            options.append(f"Code generieren: 'Erstelle eine Funktion/Klasse für...'")
            options.append(f"Datei-Operation: 'Lege eine neue Datei an mit...'")
        
        if 'zeig' in user_lower or 'schau' in user_lower:
            options.append(f"Code analysieren: 'Analysiere den Code in...'")
            options.append(f"Datei lesen: 'Zeige den Inhalt von...'")
            options.append(f"Erklärung: 'Erkläre mir...'")
        
        if 'was' in user_lower and ('weißt' in user_lower or 'kennst' in user_lower):
            options.append(f"Aus Memory abrufen: 'Was hast du dir über X gemerkt?'")
            options.append(f"Allgemeine Frage: 'Was ist X?'")
        
        if 'hilf' in user_lower or 'help' in user_lower:
            options.append(f"Code schreiben: 'Hilf mir eine Funktion zu schreiben'")
            options.append(f"Erklärung: 'Erkläre mir wie X funktioniert'")
            options.append(f"Fehler beheben: 'Hilf mir diesen Bug zu finden'")
        
        # Fallback-Optionen wenn keine spezifischen erkannt
        if not options:
            options = [
                "Code analysieren oder reviewen",
                "Neuen Code generieren",
                "Bestehenden Code verbessern",
                "Eine Datei lesen oder bearbeiten",
                "Eine Frage beantworten",
            ]
        
        result.clarification_options = options[:4]  # Max 4 Optionen
        result.reasoning = f"Unsicher (confidence={result.confidence:.2f}). Bitte konkretisieren."
        
        return result
    
    def _evict_cache_if_needed(self):
        """Entferne alte Cache-Einträge wenn nötig."""
        if len(self._cache) > self.config.cache_max_size:
            to_remove = len(self._cache) // 10
            keys_to_remove = list(self._cache.keys())[:to_remove]
            for key in keys_to_remove:
                del self._cache[key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Hole Statistiken (WP 4.3 erweitert)."""
        total = self._stats['total_calls']
        avg_latency = (
            self._stats['total_latency_ms'] / total
            if total > 0 else 0
        )
        
        # Cache Hit Rates berechnen
        exact_hit_rate = self._stats['cache_hits'] / total if total > 0 else 0
        semantic_hit_rate = self._stats['semantic_cache_hits'] / total if total > 0 else 0
        fast_path_rate = self._stats['fast_path_hits'] / total if total > 0 else 0
        total_cache_rate = exact_hit_rate + semantic_hit_rate + fast_path_rate
        
        return {
            **self._stats,
            'avg_latency_ms': round(avg_latency, 2),
            'exact_cache_hit_rate': round(exact_hit_rate, 3),
            'semantic_cache_hit_rate': round(semantic_hit_rate, 3),
            'fast_path_rate': round(fast_path_rate, 3),
            'total_cache_rate': round(total_cache_rate, 3),
            'exact_cache_size': len(self._cache),
            'semantic_cache_size': len(self._semantic_cache),
            'llm_call_rate': round(self._stats['llm_calls'] / total, 3) if total > 0 else 0,
        }
    
    def clear_cache(self):
        """Leere beide Caches (Exact + Semantic)."""
        self._cache.clear()
        self._semantic_cache.clear()


# ═════════════════════════════════════════════════════════════
# FACTORY & HELPERS
# ═════════════════════════════════════════════════════════════

def create_task_classifier(
    model: str = "qwen2.5:7b",
    cache_enabled: bool = True,
) -> TaskIntentClassifier:
    """
    Factory-Funktion für TaskIntentClassifier.
    
    Args:
        model: Ollama-Modell für Klassifikation
        cache_enabled: Cache aktivieren
        
    Returns:
        Konfigurierter TaskIntentClassifier
    """
    config = TaskClassifierConfig(
        model=model,
        cache_enabled=cache_enabled,
    )
    return TaskIntentClassifier(config=config)


# ═════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═════════════════════════════════════════════════════════════

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    classifier = create_task_classifier()
    
    test_cases = [
        "Analysiere diesen Code",
        "Schau dir das mal an",
        "Erstelle eine Funktion die X macht",
        "Mach mir was das Dateien lesen kann",
        "Was ist der Unterschied zwischen Threads und Prozessen?",
        "Hallo BA",
        "Suche im Web nach Python 3.13 Features",
        "Merke dir dass ich an POE arbeite",
        "Führe den Test aus",
        "Zeig mir den Inhalt von config.yaml",
    ]
    
    print("Task Intent Classifier Test")
    print("=" * 70)
    
    for test in test_cases:
        result = classifier.classify(test)
        print(f"\nInput: {test}")
        print(f"  Intent: {result.intent.value} → Target: {result.target.value}")
        print(f"  Tools: {result.requires_tools} {result.suggested_tools}")
        print(f"  Time: {result.classification_time_ms:.1f}ms")
    
    print("\n" + "=" * 70)
    print("Stats:", classifier.get_stats())
