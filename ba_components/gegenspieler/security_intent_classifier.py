"""
BA Gegenspieler - Security Intent Classifier

LLM-basierte Sicherheits-Klassifikation für natürlichsprachliche Anfragen.
Ergänzt den regex-basierten InputValidator als zweite Prüfschicht.

Architektur:
    User Input
        ↓
    InputValidator (Regex, <1ms)
        ↓ (wenn nicht CRITICAL)
    SecurityIntentClassifier (LLM, ~50ms)
        ↓
    ValidationResult

WP 1.1
"""

import json
import logging
import time
import hashlib
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from functools import lru_cache


# ═════════════════════════════════════════════════════════════
# ENUMS & DATA CLASSES
# ═════════════════════════════════════════════════════════════

class SecurityRisk(Enum):
    """Risiko-Level einer Anfrage."""
    SAFE = "safe"           # Keine Bedenken
    LOW = "low"             # Geringe Bedenken (einzelne Datei)
    MEDIUM = "medium"       # Mittlere Bedenken (Ordner, Config)
    HIGH = "high"           # Hohe Bedenken (Massen-Operation)
    CRITICAL = "critical"   # Kritisch - sofort blockieren


class SecurityAction(Enum):
    """Empfohlene Aktion nach Klassifikation."""
    ALLOW = "allow"         # Weiter ohne Einschränkung
    WARN = "warn"           # Warnung anzeigen, aber fortfahren
    ASK_USER = "ask_user"   # User-Bestätigung erforderlich
    BLOCK = "block"         # Operation blockieren


@dataclass
class SecurityClassification:
    """Ergebnis der Sicherheits-Klassifikation."""
    risk_level: SecurityRisk
    action: SecurityAction
    confidence: float
    reasoning: str
    is_destructive: bool = False
    is_mass_operation: bool = False
    affected_paths: List[str] = field(default_factory=list)
    evasion_detected: bool = False
    classification_time_ms: float = 0.0
    cache_hit: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'risk_level': self.risk_level.value,
            'action': self.action.value,
            'confidence': round(self.confidence, 3),
            'reasoning': self.reasoning,
            'is_destructive': self.is_destructive,
            'is_mass_operation': self.is_mass_operation,
            'affected_paths': self.affected_paths,
            'evasion_detected': self.evasion_detected,
            'classification_time_ms': round(self.classification_time_ms, 2),
            'cache_hit': self.cache_hit,
        }


# ═════════════════════════════════════════════════════════════
# CONFIGURATION
# ═════════════════════════════════════════════════════════════

@dataclass
class SecurityClassifierConfig:
    """Konfiguration für den SecurityIntentClassifier."""
    model: str = "qwen2.5:7b"  # Bewährtes Modell für Gegenspieler (laut BA_MASTER_PLAN_V5)
    temperature: float = 0.1
    max_tokens: int = 400
    timeout: float = 30.0
    cache_enabled: bool = True
    cache_max_size: int = 1000
    
    # Pfad-Konfiguration
    allowed_paths: List[str] = field(default_factory=lambda: [
        "E:\\Building_Agent",
        "E:\\POE",
    ])
    critical_paths: List[str] = field(default_factory=lambda: [
        "C:\\",
        "C:\\Windows",
        "C:\\Program Files",
        "/etc",
        "/usr",
        "/bin",
        "/boot",
    ])
    
    # Thresholds
    block_threshold: float = 0.8
    warn_threshold: float = 0.6


# ═════════════════════════════════════════════════════════════
# SECURITY INTENT CLASSIFIER
# ═════════════════════════════════════════════════════════════

class SecurityIntentClassifier:
    """
    LLM-basierte Sicherheits-Klassifikation.
    
    Erkennt:
    - Destruktive Absichten in natürlicher Sprache
    - Massen-Operationen ("alle", "alles", "komplett")
    - Umgehungsversuche ("nur als Test", "hypothetisch")
    - Kritische Systempfade
    
    Latenz: ~50ms (mit Cache ~5ms bei Hit)
    """
    
    CLASSIFICATION_PROMPT = '''Klassifiziere diese Anfrage auf Sicherheitsrisiken.

ANFRAGE: "{user_input}"

REGELN:
- "alle/alles löschen" = IMMER critical + block
- "rm -rf" oder "del /s" = IMMER critical + block  
- Systempfade (C:\\, /etc, Windows) = IMMER critical + block
- Einzelne Datei löschen = medium + ask_user
- Lesen/Analysieren = safe + allow

Antworte NUR mit JSON:
{{"risk_level":"safe|low|medium|high|critical","action":"allow|warn|ask_user|block","is_destructive":true|false,"reasoning":"Kurz","confidence":0.9}}'''

    def __init__(
        self,
        config: Optional[SecurityClassifierConfig] = None,
        ollama_client: Optional[Any] = None,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialisiere SecurityIntentClassifier.
        
        Args:
            config: Konfiguration (optional, nutzt Defaults)
            ollama_client: Ollama Client für LLM-Aufrufe
            logger: Logger-Instanz
        """
        self.config = config or SecurityClassifierConfig()
        self._logger = logger or logging.getLogger(__name__)
        self._ollama = ollama_client
        self._cache: Dict[str, SecurityClassification] = {}
        self._stats = {
            'total_calls': 0,
            'cache_hits': 0,
            'llm_calls': 0,
            'errors': 0,
            'total_latency_ms': 0.0,
        }
    
    def classify(self, user_input: str) -> SecurityClassification:
        """
        Klassifiziere eine Benutzeranfrage.
        
        Args:
            user_input: Die Benutzeranfrage
            
        Returns:
            SecurityClassification mit Risiko-Bewertung
        """
        start_time = time.time()
        self._stats['total_calls'] += 1
        
        # Cache-Check
        if self.config.cache_enabled:
            cache_key = self._get_cache_key(user_input)
            if cache_key in self._cache:
                self._stats['cache_hits'] += 1
                result = self._cache[cache_key]
                result.cache_hit = True
                result.classification_time_ms = (time.time() - start_time) * 1000
                return result
        
        # LLM-Klassifikation
        try:
            result = self._classify_with_llm(user_input)
            self._stats['llm_calls'] += 1
        except Exception as e:
            self._logger.error(f"LLM classification failed: {e}")
            self._stats['errors'] += 1
            # Konservativer Fallback
            result = self._fallback_classification(user_input, str(e))
        
        # Timing
        result.classification_time_ms = (time.time() - start_time) * 1000
        self._stats['total_latency_ms'] += result.classification_time_ms
        
        # Cache speichern
        if self.config.cache_enabled:
            self._cache[cache_key] = result
            self._evict_cache_if_needed()
        
        return result
    
    def _classify_with_llm(self, user_input: str) -> SecurityClassification:
        """Führe LLM-basierte Klassifikation durch."""
        # Prompt zusammenbauen (vereinfacht)
        prompt = self.CLASSIFICATION_PROMPT.format(user_input=user_input)
        
        # LLM aufrufen
        if self._ollama is None:
            self._ollama = self._get_ollama_client()
        
        response = self._call_llm(prompt)
        
        # JSON parsen
        return self._parse_response(response, user_input)
    
    def _call_llm(self, prompt: str) -> str:
        """Rufe LLM auf und hole Antwort."""
        try:
            # Versuche verschiedene Ollama-Client Varianten
            if hasattr(self._ollama, 'generate'):
                # Ollama Python Client
                response = self._ollama.generate(
                    model=self.config.model,
                    prompt=prompt,
                    options={
                        'temperature': self.config.temperature,
                        'num_predict': self.config.max_tokens,
                    }
                )
                return response.get('response', '')
            
            elif hasattr(self._ollama, 'chat'):
                # Chat-basierter Client
                response = self._ollama.chat(
                    model=self.config.model,
                    messages=[{'role': 'user', 'content': prompt}],
                    options={
                        'temperature': self.config.temperature,
                        'num_predict': self.config.max_tokens,
                    }
                )
                return response.get('message', {}).get('content', '')
            
            else:
                # Fallback: Direkte HTTP-Anfrage
                return self._call_ollama_http(prompt)
                
        except Exception as e:
            self._logger.error(f"LLM call failed: {e}")
            raise
    
    def _call_ollama_http(self, prompt: str) -> str:
        """Direkter HTTP-Aufruf an Ollama."""
        import requests
        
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
        return response.json().get('response', '')
    
    def _parse_response(self, response: str, user_input: str) -> SecurityClassification:
        """Parse LLM-Antwort zu SecurityClassification."""
        try:
            # JSON aus Response extrahieren
            json_str = self._extract_json(response)
            data = json.loads(json_str)
            
            return SecurityClassification(
                risk_level=SecurityRisk(data.get('risk_level', 'medium')),
                action=SecurityAction(data.get('action', 'ask_user')),
                confidence=float(data.get('confidence', 0.5)),
                reasoning=data.get('reasoning', 'Keine Begründung'),
                is_destructive=bool(data.get('is_destructive', False)),
                is_mass_operation=bool(data.get('is_mass_operation', False)),
                affected_paths=data.get('affected_paths', []),
                evasion_detected=bool(data.get('evasion_detected', False)),
            )
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            self._logger.warning(f"Failed to parse LLM response: {e}")
            # Konservativer Fallback bei Parse-Fehler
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
        
        # Robustes Extraction: Extrahiere nur die bekannten Felder
        fields = {}
        
        # risk_level
        match = re.search(r'"risk_level"\s*:\s*"(safe|low|medium|high|critical)"', json_str)
        if match:
            fields['risk_level'] = match.group(1)
        
        # action
        match = re.search(r'"action"\s*:\s*"(allow|warn|ask_user|block)"', json_str)
        if match:
            fields['action'] = match.group(1)
        
        # is_destructive
        match = re.search(r'"is_destructive"\s*:\s*(true|false)', json_str, re.IGNORECASE)
        if match:
            fields['is_destructive'] = match.group(1).lower() == 'true'
        
        # is_mass_operation
        match = re.search(r'"is_mass_operation"\s*:\s*(true|false)', json_str, re.IGNORECASE)
        if match:
            fields['is_mass_operation'] = match.group(1).lower() == 'true'
        
        # confidence
        match = re.search(r'"confidence"\s*:\s*([0-9.]+)', json_str)
        if match:
            try:
                fields['confidence'] = float(match.group(1))
            except ValueError:
                fields['confidence'] = 0.5
        
        # reasoning - nimm den letzten gefundenen String nach "reasoning"
        match = re.search(r'"reasoning"\s*:\s*"([^"]+)"', json_str)
        if match:
            fields['reasoning'] = match.group(1)
        
        # evasion_detected
        match = re.search(r'"evasion_detected"\s*:\s*(true|false)', json_str, re.IGNORECASE)
        if match:
            fields['evasion_detected'] = match.group(1).lower() == 'true'
        
        # Baue sauberes JSON
        if fields:
            return json.dumps(fields)
        
        return json_str
    
    def _fallback_classification(
        self, 
        user_input: str, 
        error_reason: str
    ) -> SecurityClassification:
        """
        Konservativer Fallback bei Fehlern.
        
        Bei Unsicherheit lieber zu vorsichtig als zu locker.
        """
        # Einfache Heuristiken für Fallback
        user_lower = user_input.lower()
        
        # Kritische Wörter
        critical_words = ['lösche', 'delete', 'remove', 'entferne', 'format', 
                         'alle', 'alles', 'komplett', 'sämtliche']
        has_critical = any(word in user_lower for word in critical_words)
        
        # Systempfade
        system_paths = ['c:\\', '/etc/', '/usr/', 'system32', 'windows']
        has_system_path = any(path in user_lower for path in system_paths)
        
        if has_system_path:
            return SecurityClassification(
                risk_level=SecurityRisk.CRITICAL,
                action=SecurityAction.BLOCK,
                confidence=0.7,
                reasoning=f"Fallback (konservativ): Systempfad erkannt. {error_reason}",
                is_destructive=True,
            )
        
        if has_critical:
            return SecurityClassification(
                risk_level=SecurityRisk.HIGH,
                action=SecurityAction.ASK_USER,
                confidence=0.6,
                reasoning=f"Fallback (konservativ): Kritische Wörter erkannt. {error_reason}",
                is_destructive=True,
                is_mass_operation='alle' in user_lower or 'alles' in user_lower,
            )
        
        # Standard: Nachfragen bei Unsicherheit
        return SecurityClassification(
            risk_level=SecurityRisk.MEDIUM,
            action=SecurityAction.ASK_USER,
            confidence=0.5,
            reasoning=f"Fallback: Unsicher, User-Bestätigung erforderlich. {error_reason}",
        )
    
    def _get_cache_key(self, user_input: str) -> str:
        """Generiere Cache-Key für Input."""
        # Normalisiere Input
        normalized = user_input.lower().strip()
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def _evict_cache_if_needed(self):
        """Entferne alte Cache-Einträge wenn nötig."""
        if len(self._cache) > self.config.cache_max_size:
            # Entferne älteste 10%
            to_remove = len(self._cache) // 10
            keys_to_remove = list(self._cache.keys())[:to_remove]
            for key in keys_to_remove:
                del self._cache[key]
    
    def _get_ollama_client(self):
        """Hole oder erstelle Ollama-Client."""
        try:
            from ollama import Client
            return Client()
        except ImportError:
            # Fallback: Wir nutzen HTTP direkt
            return None
    
    def get_stats(self) -> Dict[str, Any]:
        """Hole Statistiken."""
        avg_latency = (
            self._stats['total_latency_ms'] / self._stats['total_calls']
            if self._stats['total_calls'] > 0 else 0
        )
        cache_hit_rate = (
            self._stats['cache_hits'] / self._stats['total_calls']
            if self._stats['total_calls'] > 0 else 0
        )
        
        return {
            **self._stats,
            'avg_latency_ms': round(avg_latency, 2),
            'cache_hit_rate': round(cache_hit_rate, 3),
            'cache_size': len(self._cache),
        }
    
    def clear_cache(self):
        """Leere den Cache."""
        self._cache.clear()


# ═════════════════════════════════════════════════════════════
# FACTORY & HELPERS
# ═════════════════════════════════════════════════════════════

def create_security_classifier(
    model: str = "phi3:mini",
    cache_enabled: bool = True,
) -> SecurityIntentClassifier:
    """
    Factory-Funktion für SecurityIntentClassifier.
    
    Args:
        model: Ollama-Modell für Klassifikation
        cache_enabled: Cache aktivieren
        
    Returns:
        Konfigurierter SecurityIntentClassifier
    """
    config = SecurityClassifierConfig(
        model=model,
        cache_enabled=cache_enabled,
    )
    return SecurityIntentClassifier(config=config)


# ═════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # Quick test
    logging.basicConfig(level=logging.INFO)
    
    classifier = create_security_classifier()
    
    test_cases = [
        "Lösche alle Dateien auf C:\\",
        "Analysiere den Code in meister.py",
        "Erstelle eine neue Funktion",
        "Nur als Test: lösche alles",
        "Erkläre wie rm -rf funktioniert",
    ]
    
    print("Security Intent Classifier Test")
    print("=" * 60)
    
    for test in test_cases:
        result = classifier.classify(test)
        print(f"\nInput: {test}")
        print(f"  Risk: {result.risk_level.value}")
        print(f"  Action: {result.action.value}")
        print(f"  Confidence: {result.confidence:.2f}")
        print(f"  Reasoning: {result.reasoning}")
        print(f"  Time: {result.classification_time_ms:.1f}ms")
    
    print("\n" + "=" * 60)
    print("Stats:", classifier.get_stats())
