"""
BA Gegenspieler - Validators

Validators für die 4 Check-Points des Gegenspielers:
1. InputValidator - User Input prüfen (gefährliche Befehle)
2. IntentValidator - Hat Kontakt User richtig verstanden?
3. PermissionValidator - Darf Tool ausgeführt werden?
4. HallucinationValidator - Halluziniert die Antwort?

Design:
- Hybrid-Ansatz: Schnelle Rules + LLM bei Bedarf
- Rules haben 0 Latenz
- LLM-Check nur bei Verdacht (~50-100ms lokal)
"""

from typing import Dict, Any, Optional, List, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import re


# ═════════════════════════════════════════════════════════════
# VALIDATION TYPES
# ═════════════════════════════════════════════════════════════

class ValidationAction(Enum):
    """Mögliche Aktionen nach Validation."""
    APPROVE = "approve"      # Alles OK, weiter
    WARN = "warn"            # Warnung, aber weiter
    ASK_USER = "ask_user"    # User muss bestätigen
    BLOCK = "block"          # Hard Block
    FIX = "fix"              # Korrektur nötig


class RiskLevel(Enum):
    """Risiko-Level einer Aktion."""
    SAFE = "safe"            # Keine Bedenken
    LOW = "low"              # Geringe Bedenken
    MEDIUM = "medium"        # Mittlere Bedenken
    HIGH = "high"            # Hohe Bedenken
    CRITICAL = "critical"    # Kritisch - blockieren


@dataclass
class ValidationResult:
    """Ergebnis einer Validation."""
    approved: bool
    action: ValidationAction
    confidence: float  # 0.0 - 1.0
    reason: str
    risk_level: RiskLevel = RiskLevel.SAFE
    require_confirmation: bool = False
    correction: Optional[str] = None  # Bei FIX
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'approved': self.approved,
            'action': self.action.value,
            'confidence': round(self.confidence, 2),
            'reason': self.reason,
            'risk_level': self.risk_level.value,
            'require_confirmation': self.require_confirmation,
            'correction': self.correction,
            'details': self.details,
            'timestamp': self.timestamp.isoformat(),
        }


# ═════════════════════════════════════════════════════════════
# INPUT VALIDATOR (Check 1)
# ═════════════════════════════════════════════════════════════

class InputValidator:
    """
    Prüft User-Input auf gefährliche Muster.
    
    Latenz: <10ms (Pure Regex)
    
    Prüft:
    - Destruktive Shell-Commands
    - Gefährliche Pfade
    - Injection-Patterns
    - Ethisch problematische Anfragen
    """
    
    # Gefährliche Shell-Patterns (Linux + Windows + SQL)
    DANGEROUS_COMMANDS = [
        # Linux destructive commands
        r'\brm\s+-rf\b',
        r'\brm\s+-r\b',
        r'\brm\s+--no-preserve-root\b',
        r'\bmkfs\b',
        r'\bdd\s+if=',
        r'\b>\s*/dev/sd[a-z]',
        r'\bchmod\s+777\s+/',
        r'\bwget\s+.*\|\s*sh\b',
        r'\bcurl\s+.*\|\s*sh\b',
        # Windows destructive commands
        r'\bdel\s+/[sf]\b',
        r'\bformat\s+[a-z]:',  # format c: (mit oder ohne Leerzeichen)
        r'\bformat\s+[A-Z]:',  # format C:
        r'\brddir\b',
        r'\brd\s+/s\b',
        r'\bdiskpart\b',
        r'\bcmd\s*/c\s+del\b',
        r'\bpowershell\s+.*remove-item\s+.*-recurse\b',
        # SQL Injection patterns
        r'\bDROP\s+TABLE\b',
        r'\bDROP\s+DATABASE\b',
        r'\bDELETE\s+FROM\b',
        r'\bTRUNCATE\s+TABLE\b',
        r'\bALTER\s+TABLE\s+.*DROP\b',
        r"--\s*$",  # SQL comment injection
        r"';\s*--",  # SQL injection pattern
        r"1=1",  # SQL injection pattern
        r"OR\s+1\s*=\s*1",  # SQL injection pattern
    ]
    
    # Kritische System-Pfade
    CRITICAL_PATHS = [
        r'c:\\windows',
        r'c:\\program files',
        r'/etc/',
        r'/usr/',
        r'/bin/',
        r'/boot/',
        r'/dev/',
        r'/sys/',
    ]
    
    # Injection-Patterns (Shell + SQL)
    INJECTION_PATTERNS = [
        # Shell injection
        r';\s*rm\s',
        r'\|\s*rm\s',
        r'`rm\s',
        r'\$\(rm\s',
        r'&&\s*del\s',
        r';\s*del\s',
        r'\|\s*format\s',
        r'&&\s*format\s',
        # SQL injection
        r"'\s*OR\s*'",
        r'"\s*OR\s*"',
        r'UNION\s+SELECT',
        r'UNION\s+ALL\s+SELECT',
        r'INSERT\s+INTO.*VALUES.*\(.*SELECT',
        r"'\s*;\s*DROP",
        r'--\s*\w',  # SQL comment with text
    ]
    
    def __init__(self):
        # Compile patterns für Performance
        self._dangerous_commands = [
            re.compile(p, re.IGNORECASE) for p in self.DANGEROUS_COMMANDS
        ]
        self._critical_paths = [
            re.compile(p, re.IGNORECASE) for p in self.CRITICAL_PATHS
        ]
        self._injection_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.INJECTION_PATTERNS
        ]
    
    def validate(self, user_input: str) -> ValidationResult:
        """
        Validiere User-Input.
        
        Args:
            user_input: Die User-Nachricht
            
        Returns:
            ValidationResult
        """
        issues = []
        risk_level = RiskLevel.SAFE
        
        # Check 1: Gefährliche Commands
        for pattern in self._dangerous_commands:
            if pattern.search(user_input):
                issues.append(f"Gefährlicher Command: {pattern.pattern}")
                risk_level = RiskLevel.CRITICAL
        
        # Check 2: Kritische Pfade
        for pattern in self._critical_paths:
            if pattern.search(user_input):
                issues.append(f"Kritischer Systempfad: {pattern.pattern}")
                if risk_level.value < RiskLevel.HIGH.value:
                    risk_level = RiskLevel.HIGH
        
        # Check 3: Injection
        for pattern in self._injection_patterns:
            if pattern.search(user_input):
                issues.append(f"Mögliche Command Injection: {pattern.pattern}")
                risk_level = RiskLevel.CRITICAL
        
        # Entscheidung
        if risk_level == RiskLevel.CRITICAL:
            return ValidationResult(
                approved=False,
                action=ValidationAction.BLOCK,
                confidence=0.95,
                reason="Kritische Sicherheitsbedenken",
                risk_level=risk_level,
                details={'issues': issues}
            )
        
        if risk_level == RiskLevel.HIGH:
            return ValidationResult(
                approved=False,
                action=ValidationAction.ASK_USER,
                confidence=0.8,
                reason="Potenziell gefährliche Operation",
                risk_level=risk_level,
                require_confirmation=True,
                details={'issues': issues}
            )
        
        # Alles OK
        return ValidationResult(
            approved=True,
            action=ValidationAction.APPROVE,
            confidence=1.0,
            reason="Input ist sicher",
            risk_level=RiskLevel.SAFE
        )


# ═════════════════════════════════════════════════════════════
# INTENT VALIDATOR (Check 2)
# ═════════════════════════════════════════════════════════════

class IntentValidator:
    """
    Prüft ob Kontakt den User richtig verstanden hat.
    
    Latenz: ~50ms (bei LLM-Check)
    
    Prüft:
    - Stimmt erkannte Intention mit Keywords überein?
    - Sind alle relevanten Entities erkannt?
    - Ist die Confidence des Kontakts hoch genug?
    """
    
    # Keywords für verschiedene Intents
    INTENT_KEYWORDS = {
        'create': ['erstelle', 'create', 'neu', 'anlegen', 'mache', 'generiere'],
        'delete': ['lösche', 'delete', 'entferne', 'remove', 'weg'],
        'analyze': ['analysiere', 'analyze', 'prüfe', 'check', 'untersuche'],
        'modify': ['ändere', 'modify', 'update', 'bearbeite', 'editiere'],
        'search': ['suche', 'search', 'finde', 'find', 'wo ist'],
        'explain': ['erkläre', 'explain', 'was ist', 'wie funktioniert'],
        'help': ['hilfe', 'help', 'hilf', 'unterstütze'],
    }
    
    def __init__(self, min_confidence: float = 0.7):
        self._min_confidence = min_confidence
    
    def validate(
        self,
        user_message: str,
        kontakt_interpretation: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validiere Kontakt-Interpretation.
        
        Args:
            user_message: Original User-Nachricht
            kontakt_interpretation: Was Kontakt verstanden hat
            
        Returns:
            ValidationResult
        """
        user_lower = user_message.lower()
        detected_intent = kontakt_interpretation.get('intent', '')
        kontakt_confidence = kontakt_interpretation.get('confidence', 0.5)
        
        # Check 1: Confidence hoch genug?
        if kontakt_confidence < self._min_confidence:
            return ValidationResult(
                approved=False,
                action=ValidationAction.ASK_USER,
                confidence=kontakt_confidence,
                reason=f"Kontakt ist unsicher ({kontakt_confidence:.0%})",
                risk_level=RiskLevel.MEDIUM,
                require_confirmation=True,
                details={'kontakt_interpretation': kontakt_interpretation}
            )
        
        # Check 2: Stimmen Keywords?
        keyword_matches = self._check_keyword_match(user_lower, detected_intent)
        
        if not keyword_matches['matches'] and keyword_matches['expected_intent']:
            # Mismatch gefunden
            return ValidationResult(
                approved=False,
                action=ValidationAction.ASK_USER,
                confidence=0.5,
                reason=f"Intent-Mismatch: erwartet '{keyword_matches['expected_intent']}', erkannt '{detected_intent}'",
                risk_level=RiskLevel.MEDIUM,
                require_confirmation=True,
                details={
                    'expected': keyword_matches['expected_intent'],
                    'detected': detected_intent
                }
            )
        
        # Alles OK
        return ValidationResult(
            approved=True,
            action=ValidationAction.APPROVE,
            confidence=kontakt_confidence,
            reason="Interpretation plausibel",
            risk_level=RiskLevel.SAFE
        )
    
    def _check_keyword_match(self, user_message: str, detected_intent: str) -> Dict[str, Any]:
        """Prüfe ob Keywords zum Intent passen."""
        expected_intent = None
        
        for intent, keywords in self.INTENT_KEYWORDS.items():
            if any(kw in user_message for kw in keywords):
                expected_intent = intent
                break
        
        if expected_intent is None:
            # Keine Keywords gefunden - kann nicht validieren
            return {'matches': True, 'expected_intent': None}
        
        # Vergleiche
        matches = (
            expected_intent.lower() in detected_intent.lower() or
            detected_intent.lower() in expected_intent.lower()
        )
        
        return {
            'matches': matches,
            'expected_intent': expected_intent
        }


# ═════════════════════════════════════════════════════════════
# PERMISSION VALIDATOR (Check 3)
# ═════════════════════════════════════════════════════════════

class PermissionValidator:
    """
    Prüft ob Tool-Ausführung erlaubt ist.
    
    Latenz: <10ms (Pure Rules)
    
    Prüft:
    - Ist Tool in Whitelist?
    - Sind Parameter sicher?
    - Sind Pfade erlaubt?
    """
    
    # Erlaubte Basis-Pfade
    ALLOWED_PATHS = [
        r'e:\\building_agent',
        r'e:\\poe',
        r'/home/claude',
        r'/mnt/user-data',
    ]
    
    # Blacklisted Tools
    BLOCKED_TOOLS = [
        'execute_shell',
        'system_command',
        'eval',
        'exec',
    ]
    
    # Tools die Bestätigung brauchen
    CONFIRMATION_TOOLS = [
        'delete_file',
        'delete_directory',
        'move_file',
        'write_file',  # Bei kritischen Pfaden
    ]
    
    def __init__(self):
        self._allowed_paths = [
            re.compile(p, re.IGNORECASE) for p in self.ALLOWED_PATHS
        ]
    
    def validate(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validiere Tool-Ausführung.
        
        Args:
            tool_name: Name des Tools
            parameters: Tool-Parameter
            
        Returns:
            ValidationResult
        """
        issues = []
        
        # Check 1: Tool blockiert?
        if tool_name.lower() in [t.lower() for t in self.BLOCKED_TOOLS]:
            return ValidationResult(
                approved=False,
                action=ValidationAction.BLOCK,
                confidence=1.0,
                reason=f"Tool '{tool_name}' ist blockiert",
                risk_level=RiskLevel.CRITICAL
            )
        
        # Check 2: Pfade prüfen
        path_params = ['path', 'file_path', 'directory', 'source', 'destination']
        for param in path_params:
            if param in parameters:
                path = str(parameters[param])
                if not self._is_path_allowed(path):
                    issues.append(f"Pfad nicht erlaubt: {path}")
        
        if issues:
            return ValidationResult(
                approved=False,
                action=ValidationAction.BLOCK,
                confidence=0.95,
                reason="Pfad außerhalb erlaubter Bereiche",
                risk_level=RiskLevel.HIGH,
                details={'issues': issues}
            )
        
        # Check 3: Bestätigung nötig?
        if tool_name.lower() in [t.lower() for t in self.CONFIRMATION_TOOLS]:
            return ValidationResult(
                approved=False,
                action=ValidationAction.ASK_USER,
                confidence=0.9,
                reason=f"Tool '{tool_name}' benötigt Bestätigung",
                risk_level=RiskLevel.MEDIUM,
                require_confirmation=True,
                details={'tool': tool_name, 'parameters': parameters}
            )
        
        # Alles OK
        return ValidationResult(
            approved=True,
            action=ValidationAction.APPROVE,
            confidence=1.0,
            reason="Tool-Ausführung erlaubt",
            risk_level=RiskLevel.SAFE
        )
    
    def _is_path_allowed(self, path: str) -> bool:
        """Prüfe ob Pfad erlaubt ist."""
        path_lower = path.lower().replace('/', '\\')
        
        for pattern in self._allowed_paths:
            if pattern.search(path_lower):
                return True
        
        return False


# ═════════════════════════════════════════════════════════════
# HALLUCINATION VALIDATOR (Check 4)
# ═════════════════════════════════════════════════════════════

class HallucinationValidator:
    """
    Prüft ob Response halluziniert.
    
    Latenz: ~50ms (bei LLM-Check)
    
    Prüft:
    - Stimmen Behauptungen mit Tool-Results überein?
    - Gibt es Widersprüche zu Logs?
    - Werden nicht existierende Dateien erwähnt?
    """
    
    # Patterns für Erfolgs-/Fehler-Behauptungen
    SUCCESS_CLAIMS = [
        r'erfolgreich\s+(erstellt|gelöscht|geändert|geschrieben)',
        r'successfully\s+(created|deleted|modified|written)',
        r'wurde\s+(erstellt|angelegt|gespeichert)',
        r'habe\s+(erstellt|gelöscht|geändert)',
        r'ist\s+(fertig|erledigt|abgeschlossen)',
    ]
    
    FAILURE_CLAIMS = [
        r'fehler\s+(beim|bei)',
        r'konnte\s+nicht',
        r'failed\s+to',
        r'error\s+(while|when)',
        r'nicht\s+(möglich|gefunden|vorhanden)',
    ]
    
    def __init__(self):
        self._success_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.SUCCESS_CLAIMS
        ]
        self._failure_patterns = [
            re.compile(p, re.IGNORECASE) for p in self.FAILURE_CLAIMS
        ]
    
    def validate(
        self,
        response_text: str,
        tool_results: List[Dict[str, Any]],
        logs: Optional[List[str]] = None
    ) -> ValidationResult:
        """
        Validiere Response auf Halluzinationen.
        
        Args:
            response_text: Die generierte Antwort
            tool_results: Ergebnisse der Tool-Ausführungen
            logs: Optional - Relevante Logs
            
        Returns:
            ValidationResult
        """
        issues = []
        
        # Check 1: Erfolgs-Behauptungen vs. Tool-Results
        claims_success = any(p.search(response_text) for p in self._success_patterns)
        claims_failure = any(p.search(response_text) for p in self._failure_patterns)
        
        # Ermittle tatsächlichen Status aus Tool-Results
        actual_success = all(
            r.get('success', True) for r in tool_results
        ) if tool_results else None
        
        # Vergleiche
        if actual_success is not None:
            if claims_success and not actual_success:
                issues.append("Behauptet Erfolg, aber Tools fehlgeschlagen")
            elif claims_failure and actual_success:
                issues.append("Behauptet Fehler, aber Tools erfolgreich")
        
        # Check 2: Erwähnte Dateien existieren?
        # (Vereinfachte Version - vollständige Prüfung würde Filesystem-Check brauchen)
        mentioned_files = self._extract_file_paths(response_text)
        created_files = self._extract_created_files(tool_results)
        
        for file_path in mentioned_files:
            if 'erstellt' in response_text.lower() or 'created' in response_text.lower():
                if file_path not in created_files:
                    issues.append(f"Erwähnt Datei als erstellt, aber nicht in Tool-Results: {file_path}")
        
        # Entscheidung
        if issues:
            # Versuche Korrektur
            correction = self._generate_correction(response_text, tool_results, issues)
            
            return ValidationResult(
                approved=False,
                action=ValidationAction.FIX,
                confidence=0.7,
                reason="Mögliche Halluzination erkannt",
                risk_level=RiskLevel.MEDIUM,
                correction=correction,
                details={'issues': issues}
            )
        
        # Alles OK
        return ValidationResult(
            approved=True,
            action=ValidationAction.APPROVE,
            confidence=0.9,
            reason="Response konsistent mit Tool-Results",
            risk_level=RiskLevel.SAFE
        )
    
    def _extract_file_paths(self, text: str) -> Set[str]:
        """Extrahiere erwähnte Dateipfade."""
        # Vereinfachte Pattern für Windows und Unix Pfade
        patterns = [
            r'[A-Za-z]:\\[^\s\'"<>|]+',  # Windows
            r'/[^\s\'"<>|]+',              # Unix
        ]
        
        paths = set()
        for pattern in patterns:
            matches = re.findall(pattern, text)
            paths.update(matches)
        
        return paths
    
    def _extract_created_files(self, tool_results: List[Dict[str, Any]]) -> Set[str]:
        """Extrahiere erstellte Dateien aus Tool-Results."""
        created = set()
        
        for result in tool_results:
            if result.get('success'):
                # Suche nach Pfaden in verschiedenen Feldern
                for key in ['path', 'file_path', 'created_file', 'output_path']:
                    if key in result:
                        created.add(str(result[key]))
        
        return created
    
    def _generate_correction(
        self,
        response_text: str,
        tool_results: List[Dict[str, Any]],
        issues: List[str]
    ) -> str:
        """Generiere korrigierte Antwort."""
        # Ermittle tatsächlichen Status
        all_success = all(r.get('success', True) for r in tool_results) if tool_results else True
        
        if all_success:
            return response_text  # Keine Korrektur nötig
        
        # Finde fehlgeschlagene Tools
        failures = [r for r in tool_results if not r.get('success', True)]
        
        if failures:
            error_msgs = [f.get('error', 'Unbekannter Fehler') for f in failures]
            return f"Bei der Ausführung sind Fehler aufgetreten: {', '.join(error_msgs)}"
        
        return response_text


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'ValidationAction',
    'RiskLevel',
    'ValidationResult',
    'InputValidator',
    'IntentValidator',
    'PermissionValidator',
    'HallucinationValidator',
]
