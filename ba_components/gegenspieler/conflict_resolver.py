"""
BA Gegenspieler - Conflict Resolver

Löst Konflikte zwischen Meister und Gegenspieler.

Strategie (aus unserer Diskussion):
1. Gegenspieler blockt → BLOCK (Sicherheit geht vor)
2. Gegenspieler warnt → USER FRAGEN
3. Confidence <70% → USER FRAGEN
4. Sonst → APPROVE

Bei echtem Patt: USER entscheidet!
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .validators import ValidationResult, ValidationAction, RiskLevel


# ═════════════════════════════════════════════════════════════
# CONFLICT TYPES
# ═════════════════════════════════════════════════════════════

class ConflictType(Enum):
    """Art des Konflikts."""
    NONE = "none"                    # Kein Konflikt
    SAFETY = "safety"                # Sicherheitsbedenken
    PERMISSION = "permission"        # Berechtigungsproblem
    INTERPRETATION = "interpretation"  # Verständnisproblem
    CONFIDENCE = "confidence"        # Unsicherheit
    HALLUCINATION = "hallucination"  # Halluzination erkannt


class ResolutionStrategy(Enum):
    """Wie der Konflikt gelöst wird."""
    APPROVE = "approve"              # Weiter machen
    BLOCK = "block"                  # Hard Block
    ASK_USER = "ask_user"            # User entscheidet
    RETRY = "retry"                  # Nochmal versuchen
    MODIFY = "modify"                # Mit Anpassung weiter


@dataclass
class ConflictResolution:
    """Ergebnis der Konflikt-Auflösung."""
    approved: bool
    strategy: ResolutionStrategy
    conflict_type: ConflictType
    reason: str
    user_message: Optional[str] = None  # Nachricht an User
    ask_user: bool = False
    modified_decision: Optional[Dict[str, Any]] = None
    meister_decision: Optional[Dict[str, Any]] = None
    gegenspieler_result: Optional[ValidationResult] = None
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'approved': self.approved,
            'strategy': self.strategy.value,
            'conflict_type': self.conflict_type.value,
            'reason': self.reason,
            'user_message': self.user_message,
            'ask_user': self.ask_user,
            'timestamp': self.timestamp.isoformat(),
        }


# ═════════════════════════════════════════════════════════════
# CONFLICT RESOLVER
# ═════════════════════════════════════════════════════════════

class ConflictResolver:
    """
    Löst Konflikte zwischen Meister und Gegenspieler.
    
    Der Gegenspieler "hält den Meister in Schach":
    - Kann Meister-Entscheidungen ablehnen
    - Kann Alternativen vorschlagen
    - Bei Patt: User entscheidet
    
    Hierarchie der Entscheidungen:
    1. BLOCK bei kritischen Sicherheitsbedenken → Keine Diskussion
    2. ASK_USER bei Unsicherheit → User ist Schiedsrichter
    3. APPROVE bei klarer Situation → Weiter machen
    """
    
    def __init__(
        self,
        min_confidence: float = 0.7,
        require_confirmation_threshold: float = 0.5
    ):
        """
        Initialize Conflict Resolver.
        
        Args:
            min_confidence: Mindest-Confidence für automatische Freigabe
            require_confirmation_threshold: Unter diesem Wert immer User fragen
        """
        self._min_confidence = min_confidence
        self._confirmation_threshold = require_confirmation_threshold
        
        # Statistiken
        self._stats = {
            'total_conflicts': 0,
            'approved': 0,
            'blocked': 0,
            'user_asked': 0,
            'by_type': {},
        }
    
    def resolve(
        self,
        meister_decision: Dict[str, Any],
        gegenspieler_result: ValidationResult
    ) -> ConflictResolution:
        """
        Löse Konflikt zwischen Meister und Gegenspieler.
        
        Args:
            meister_decision: Was der Meister will
            gegenspieler_result: Was der Gegenspieler sagt
            
        Returns:
            ConflictResolution
        """
        self._stats['total_conflicts'] += 1
        
        # Determine conflict type
        conflict_type = self._determine_conflict_type(gegenspieler_result)
        self._stats['by_type'][conflict_type.value] = \
            self._stats['by_type'].get(conflict_type.value, 0) + 1
        
        # ════════════════════════════════════════════
        # REGEL 1: Hard Block bei kritischer Sicherheit
        # ════════════════════════════════════════════
        if gegenspieler_result.action == ValidationAction.BLOCK:
            self._stats['blocked'] += 1
            return ConflictResolution(
                approved=False,
                strategy=ResolutionStrategy.BLOCK,
                conflict_type=conflict_type,
                reason=gegenspieler_result.reason,
                user_message=f"⛔ Aktion blockiert: {gegenspieler_result.reason}",
                meister_decision=meister_decision,
                gegenspieler_result=gegenspieler_result
            )
        
        # ════════════════════════════════════════════
        # REGEL 2: User fragen bei Warnung
        # ════════════════════════════════════════════
        if (gegenspieler_result.require_confirmation or 
            gegenspieler_result.action == ValidationAction.ASK_USER):
            self._stats['user_asked'] += 1
            return ConflictResolution(
                approved=False,
                strategy=ResolutionStrategy.ASK_USER,
                conflict_type=conflict_type,
                reason="User confirmation required",
                user_message=self._generate_confirmation_prompt(
                    meister_decision,
                    gegenspieler_result
                ),
                ask_user=True,
                meister_decision=meister_decision,
                gegenspieler_result=gegenspieler_result
            )
        
        # ════════════════════════════════════════════
        # REGEL 3: User fragen bei niedriger Confidence
        # ════════════════════════════════════════════
        if gegenspieler_result.confidence < self._min_confidence:
            self._stats['user_asked'] += 1
            return ConflictResolution(
                approved=False,
                strategy=ResolutionStrategy.ASK_USER,
                conflict_type=ConflictType.CONFIDENCE,
                reason="Low confidence",
                user_message=f"🤔 Ich bin unsicher ({gegenspieler_result.confidence:.0%}). Soll ich fortfahren?",
                ask_user=True,
                meister_decision=meister_decision,
                gegenspieler_result=gegenspieler_result
            )
        
        # ════════════════════════════════════════════
        # REGEL 4: Korrektur bei Halluzination
        # ════════════════════════════════════════════
        if gegenspieler_result.action == ValidationAction.FIX:
            self._stats['approved'] += 1  # Zählt als "approved" mit Modifikation
            return ConflictResolution(
                approved=True,
                strategy=ResolutionStrategy.MODIFY,
                conflict_type=ConflictType.HALLUCINATION,
                reason="Korrektur angewendet",
                modified_decision={
                    **meister_decision,
                    'correction': gegenspieler_result.correction
                },
                meister_decision=meister_decision,
                gegenspieler_result=gegenspieler_result
            )
        
        # ════════════════════════════════════════════
        # REGEL 5: Approve bei keinem Konflikt
        # ════════════════════════════════════════════
        self._stats['approved'] += 1
        return ConflictResolution(
            approved=True,
            strategy=ResolutionStrategy.APPROVE,
            conflict_type=ConflictType.NONE,
            reason="Keine Einwände",
            meister_decision=meister_decision,
            gegenspieler_result=gegenspieler_result
        )
    
    def resolve_patt(
        self,
        meister_decision: Dict[str, Any],
        gegenspieler_result: ValidationResult,
        meister_confidence: float,
        gegenspieler_confidence: float
    ) -> ConflictResolution:
        """
        Löse echtes Patt (beide unsicher, aber widersprechen sich).
        
        Bei Patt: USER ENTSCHEIDET!
        
        Args:
            meister_decision: Was der Meister will
            gegenspieler_result: Was der Gegenspieler sagt
            meister_confidence: Wie sicher ist der Meister?
            gegenspieler_confidence: Wie sicher ist der Gegenspieler?
            
        Returns:
            ConflictResolution - immer ASK_USER
        """
        self._stats['user_asked'] += 1
        
        return ConflictResolution(
            approved=False,
            strategy=ResolutionStrategy.ASK_USER,
            conflict_type=ConflictType.CONFIDENCE,
            reason="Patt-Situation - User entscheidet",
            user_message=self._generate_patt_prompt(
                meister_decision,
                gegenspieler_result,
                meister_confidence,
                gegenspieler_confidence
            ),
            ask_user=True,
            meister_decision=meister_decision,
            gegenspieler_result=gegenspieler_result
        )
    
    def _determine_conflict_type(self, result: ValidationResult) -> ConflictType:
        """Bestimme Art des Konflikts."""
        if result.action == ValidationAction.APPROVE:
            return ConflictType.NONE
        
        if result.risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            return ConflictType.SAFETY
        
        if 'permission' in result.reason.lower() or 'pfad' in result.reason.lower():
            return ConflictType.PERMISSION
        
        if 'intent' in result.reason.lower() or 'verstanden' in result.reason.lower():
            return ConflictType.INTERPRETATION
        
        if 'halluzin' in result.reason.lower() or 'inkonsistent' in result.reason.lower():
            return ConflictType.HALLUCINATION
        
        if result.confidence < self._min_confidence:
            return ConflictType.CONFIDENCE
        
        return ConflictType.NONE
    
    def _generate_confirmation_prompt(
        self,
        meister_decision: Dict[str, Any],
        gegenspieler_result: ValidationResult
    ) -> str:
        """Generiere User-Bestätigungs-Prompt."""
        action = meister_decision.get('action', 'Aktion')
        target = meister_decision.get('target', '')
        reason = gegenspieler_result.reason
        
        prompt = f"""⚠️ Bestätigung erforderlich:

**Geplante Aktion:** {action}"""
        
        if target:
            prompt += f"\n**Ziel:** {target}"
        
        prompt += f"""
**Bedenken:** {reason}

Soll ich fortfahren? (ja/nein)"""
        
        return prompt
    
    def _generate_patt_prompt(
        self,
        meister_decision: Dict[str, Any],
        gegenspieler_result: ValidationResult,
        meister_confidence: float,
        gegenspieler_confidence: float
    ) -> str:
        """Generiere Prompt für Patt-Situation."""
        action = meister_decision.get('action', 'Aktion')
        
        return f"""🤷 Patt-Situation - Deine Entscheidung ist gefragt!

**Meister möchte:** {action} (Confidence: {meister_confidence:.0%})
**Gegenspieler sagt:** {gegenspieler_result.reason} (Confidence: {gegenspieler_confidence:.0%})

Beide sind sich unsicher. Was soll ich tun?

1. **Fortfahren** - Meister-Entscheidung ausführen
2. **Abbrechen** - Aktion nicht durchführen
3. **Mehr Info** - Mir mehr Kontext geben

Deine Wahl? (1/2/3)"""
    
    def handle_user_response(
        self,
        user_response: str,
        original_resolution: ConflictResolution
    ) -> ConflictResolution:
        """
        Verarbeite User-Antwort auf Konflikt.
        
        Args:
            user_response: Was der User gesagt hat
            original_resolution: Die ursprüngliche Resolution
            
        Returns:
            Neue ConflictResolution basierend auf User-Antwort
        """
        response_lower = user_response.lower().strip()
        
        # Positive Antworten
        if response_lower in ['ja', 'yes', 'y', 'j', '1', 'fortfahren', 'weiter', 'ok']:
            return ConflictResolution(
                approved=True,
                strategy=ResolutionStrategy.APPROVE,
                conflict_type=original_resolution.conflict_type,
                reason="User hat bestätigt",
                meister_decision=original_resolution.meister_decision,
                gegenspieler_result=original_resolution.gegenspieler_result
            )
        
        # Negative Antworten
        if response_lower in ['nein', 'no', 'n', '2', 'abbrechen', 'stop', 'nicht']:
            return ConflictResolution(
                approved=False,
                strategy=ResolutionStrategy.BLOCK,
                conflict_type=original_resolution.conflict_type,
                reason="User hat abgelehnt",
                user_message="Aktion abgebrochen.",
                meister_decision=original_resolution.meister_decision,
                gegenspieler_result=original_resolution.gegenspieler_result
            )
        
        # Mehr Info
        if response_lower in ['3', 'mehr', 'info', 'details', 'warum']:
            details = original_resolution.gegenspieler_result.details if original_resolution.gegenspieler_result else {}
            return ConflictResolution(
                approved=False,
                strategy=ResolutionStrategy.ASK_USER,
                conflict_type=original_resolution.conflict_type,
                reason="User möchte mehr Info",
                user_message=f"Details: {details}\n\nMöchtest du fortfahren? (ja/nein)",
                ask_user=True,
                meister_decision=original_resolution.meister_decision,
                gegenspieler_result=original_resolution.gegenspieler_result
            )
        
        # Unklare Antwort - nochmal fragen
        return ConflictResolution(
            approved=False,
            strategy=ResolutionStrategy.ASK_USER,
            conflict_type=original_resolution.conflict_type,
            reason="Unklare Antwort",
            user_message="Ich habe dich nicht verstanden. Bitte antworte mit 'ja' oder 'nein'.",
            ask_user=True,
            meister_decision=original_resolution.meister_decision,
            gegenspieler_result=original_resolution.gegenspieler_result
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get resolver statistics."""
        total = self._stats['total_conflicts']
        return {
            **self._stats,
            'approval_rate': self._stats['approved'] / total if total > 0 else 0,
            'block_rate': self._stats['blocked'] / total if total > 0 else 0,
            'user_escalation_rate': self._stats['user_asked'] / total if total > 0 else 0,
        }


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'ConflictType',
    'ResolutionStrategy',
    'ConflictResolution',
    'ConflictResolver',
]
