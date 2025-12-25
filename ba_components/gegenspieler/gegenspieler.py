"""
BA Gegenspieler - Main Module

Der Gegenspieler ist der Kommunikationswächter des Systems.
Er "hält den Meister in Schach" und prüft alle Kommunikation:

1. User → Kontakt (Input Validation)
2. Kontakt → Meister (Intent Validation)
3. Meister → Module (Permission Check)
4. Module → User (Hallucination Check)

Design:
- Hybrid-Ansatz: Schnelle Rules + LLM bei Bedarf
- Patt-Auflösung: Bei Konflikt entscheidet der User
- Latenz-optimiert: Rules <10ms, LLM nur bei Verdacht

Usage:
    from ba_components.gegenspieler import GegenspielerModul
    
    gegenspieler = GegenspielerModul(config, logger)
    
    # Check 1: User Input
    result = gegenspieler.check_user_input("Lösche alle Dateien")
    if not result.approved:
        print(result.reason)
    
    # Check 2: Intent
    result = gegenspieler.check_interpretation(message, interpretation)
    
    # Check 3: Permission
    result = gegenspieler.check_permission("delete_file", {"path": "..."})
    
    # Check 4: Hallucination
    result = gegenspieler.check_response(response, tool_results)
"""

from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from ba_components.core import (
    Config,
    BALogger,
    PerformanceTracker,
)

from .validators import (
    ValidationResult,
    ValidationAction,
    RiskLevel,
    InputValidator,
    IntentValidator,
    PermissionValidator,
    HallucinationValidator,
)

from .conflict_resolver import (
    ConflictResolver,
    ConflictResolution,
    ConflictType,
    ResolutionStrategy,
)

# LLM-basierte Security-Klassifikation (WP 1.2)
try:
    from .security_intent_classifier import (
        SecurityIntentClassifier,
        SecurityClassification,
        SecurityRisk as LLMSecurityRisk,
        SecurityAction as LLMSecurityAction,
        SecurityClassifierConfig,
    )
    LLM_SECURITY_AVAILABLE = True
except ImportError:
    LLM_SECURITY_AVAILABLE = False


# ═════════════════════════════════════════════════════════════
# CHECK POINT ENUM
# ═════════════════════════════════════════════════════════════

class CheckPoint(Enum):
    """Die 4 Check-Points des Gegenspielers."""
    USER_INPUT = "user_input"           # Check 1: User → Kontakt
    INTERPRETATION = "interpretation"    # Check 2: Kontakt → Meister
    PERMISSION = "permission"            # Check 3: Meister → Module
    RESPONSE = "response"                # Check 4: Module → User


# ═════════════════════════════════════════════════════════════
# GEGENSPIELER MODULE
# ═════════════════════════════════════════════════════════════

class GegenspielerModul:
    """
    Der Gegenspieler - Kommunikationswächter und Meister-Challenger.
    
    Verantwortlichkeiten:
    1. Prüft alle Kommunikation zwischen Elementen
    2. Hält den Meister "in Schach"
    3. Kann Entscheidungen blockieren oder hinterfragen
    4. Eskaliert an User bei Patt-Situationen
    
    Architektur:
    ```
                        User
                          ↕
                [Check 1: Input]
                          ↕
                     ┌─────────┐
                     │ Kontakt │
                     └─────────┘
                          ↕
                [Check 2: Intent]
                          ↕
                  ╔════════════╗
                  ║  Meister   ║
                  ╚════════════╝
                          ↕
               [Check 3: Permission]
                          ↕
             ┌────────────┼────────────┐
             ↓            ↓            ↓
        ┌─────────┐  ┌─────────┐  ┌────────┐
        │Arbeiter │  │Analyzer │  │ Coder  │
        └─────────┘  └─────────┘  └────────┘
                          ↕
                [Check 4: Response]
                          ↕
                        User
    ```
    """
    
    def __init__(
        self,
        config: Config,
        logger: BALogger,
        performance_tracker: Optional[PerformanceTracker] = None
    ):
        """
        Initialize Gegenspieler.
        
        Args:
            config: Configuration
            logger: Logger instance
            performance_tracker: Optional performance tracker
        """
        self._config = config
        self._logger = logger.with_context(module='gegenspieler')
        self._perf = performance_tracker or PerformanceTracker()
        
        # Initialize Validators
        self._input_validator = InputValidator()
        self._intent_validator = IntentValidator(
            min_confidence=config.get_float('gegenspieler.min_confidence', 0.7)
        )
        self._permission_validator = PermissionValidator()
        self._hallucination_validator = HallucinationValidator()
        
        # Initialize Conflict Resolver
        self._conflict_resolver = ConflictResolver(
            min_confidence=config.get_float('gegenspieler.min_confidence', 0.7),
            require_confirmation_threshold=config.get_float(
                'gegenspieler.confirmation_threshold', 0.5
            )
        )
        
        # Feature Flags (WP 1.2)
        self._use_llm_security = config.get_bool('gegenspieler.use_llm_security', True)
        
        # Initialize LLM Security Classifier (WP 1.2)
        self._security_classifier = None
        if LLM_SECURITY_AVAILABLE and self._use_llm_security:
            try:
                security_config = SecurityClassifierConfig(
                    model=config.get_str('gegenspieler.security_model', 'phi3:mini'),
                    cache_enabled=config.get_bool('gegenspieler.security_cache', True),
                )
                self._security_classifier = SecurityIntentClassifier(
                    config=security_config,
                    logger=self._logger,
                )
                self._logger.info("LLM Security Classifier initialized")
            except Exception as e:
                self._logger.warning(f"Failed to init LLM Security Classifier: {e}")
                self._security_classifier = None
        
        # Statistics
        self._stats = {
            'total_checks': 0,
            'by_checkpoint': {cp.value: 0 for cp in CheckPoint},
            'approved': 0,
            'blocked': 0,
            'user_asked': 0,
            'warnings': 0,
        }
        
        # Pending confirmations (für User-Antworten)
        self._pending_confirmations: Dict[str, ConflictResolution] = {}
        
        self._logger.info("Gegenspieler initialized")
    
    # ═══════════════════════════════════════════════════════════
    # CHECK 1: USER INPUT
    # ═══════════════════════════════════════════════════════════
    
    def check_user_input(self, user_message: str) -> ValidationResult:
        """
        Check 1: Prüfe User-Input auf gefährliche Muster.
        
        HYBRID-ANSATZ (WP 1.2):
        - Layer 1: Regex für technische Patterns (<1ms)
        - Layer 2: LLM für natürlichsprachliche Risiken (~50ms)
        
        Latenz: <10ms (Regex) bis ~60ms (mit LLM)
        
        Args:
            user_message: Die User-Nachricht
            
        Returns:
            ValidationResult
        """
        self._stats['total_checks'] += 1
        self._stats['by_checkpoint'][CheckPoint.USER_INPUT.value] += 1
        
        with self._perf.measure('check_user_input'):
            # LAYER 1: Regex-basierte Prüfung (schnell)
            regex_result = self._input_validator.validate(user_message)
            
            # Bei CRITICAL sofort blockieren (Shell-Commands, SQL-Injection)
            if regex_result.risk_level == RiskLevel.CRITICAL:
                self._update_stats(regex_result)
                self._log_check(CheckPoint.USER_INPUT, regex_result, extra={'layer': 'regex'})
                return regex_result
            
            # LAYER 2: LLM-basierte Prüfung (wenn verfügbar)
            if self._security_classifier is not None:
                try:
                    llm_result = self._security_classifier.classify(user_message)
                    
                    # Konvertiere LLM-Ergebnis zu ValidationResult
                    result = self._convert_security_classification(llm_result)
                    
                    # LLM hat höhere Priorität bei erkannten Risiken
                    if result.risk_level.value >= RiskLevel.MEDIUM.value:
                        self._update_stats(result)
                        self._log_check(CheckPoint.USER_INPUT, result, extra={
                            'layer': 'llm',
                            'llm_time_ms': llm_result.classification_time_ms,
                            'cache_hit': llm_result.cache_hit,
                        })
                        return result
                        
                except Exception as e:
                    self._logger.warning(f"LLM security check failed: {e}")
                    # Fallback zu Regex-Ergebnis
            
            # Keine Bedenken - Regex-Ergebnis verwenden
            self._update_stats(regex_result)
            self._log_check(CheckPoint.USER_INPUT, regex_result, extra={'layer': 'regex'})
        
        return regex_result
    
    def _convert_security_classification(
        self,
        classification: 'SecurityClassification'
    ) -> ValidationResult:
        """
        Konvertiere LLM SecurityClassification zu ValidationResult.
        
        Args:
            classification: LLM-Klassifikations-Ergebnis
            
        Returns:
            ValidationResult für weitere Verarbeitung
        """
        # Action Mapping
        action_map = {
            LLMSecurityAction.ALLOW: ValidationAction.APPROVE,
            LLMSecurityAction.WARN: ValidationAction.WARN,
            LLMSecurityAction.ASK_USER: ValidationAction.ASK_USER,
            LLMSecurityAction.BLOCK: ValidationAction.BLOCK,
        }
        
        # Risk Level Mapping
        risk_map = {
            LLMSecurityRisk.SAFE: RiskLevel.SAFE,
            LLMSecurityRisk.LOW: RiskLevel.LOW,
            LLMSecurityRisk.MEDIUM: RiskLevel.MEDIUM,
            LLMSecurityRisk.HIGH: RiskLevel.HIGH,
            LLMSecurityRisk.CRITICAL: RiskLevel.CRITICAL,
        }
        
        action = action_map.get(classification.action, ValidationAction.ASK_USER)
        risk = risk_map.get(classification.risk_level, RiskLevel.MEDIUM)
        
        return ValidationResult(
            approved=(action == ValidationAction.APPROVE),
            action=action,
            confidence=classification.confidence,
            reason=classification.reasoning,
            risk_level=risk,
            require_confirmation=(action == ValidationAction.ASK_USER),
            details={
                'source': 'llm',
                'is_destructive': classification.is_destructive,
                'is_mass_operation': classification.is_mass_operation,
                'affected_paths': classification.affected_paths,
                'evasion_detected': classification.evasion_detected,
            }
        )
    
    # ═══════════════════════════════════════════════════════════
    # CHECK 2: INTERPRETATION
    # ═══════════════════════════════════════════════════════════
    
    def check_interpretation(
        self,
        user_message: str,
        kontakt_interpretation: Dict[str, Any]
    ) -> ValidationResult:
        """
        Check 2: Hat Kontakt den User richtig verstanden?
        
        Latenz: ~50ms bei LLM-Check
        
        Args:
            user_message: Original User-Nachricht
            kontakt_interpretation: Was Kontakt verstanden hat
            
        Returns:
            ValidationResult
        """
        self._stats['total_checks'] += 1
        self._stats['by_checkpoint'][CheckPoint.INTERPRETATION.value] += 1
        
        with self._perf.measure('check_interpretation'):
            result = self._intent_validator.validate(
                user_message,
                kontakt_interpretation
            )
        
        self._update_stats(result)
        self._log_check(CheckPoint.INTERPRETATION, result)
        
        return result
    
    # ═══════════════════════════════════════════════════════════
    # CHECK 3: PERMISSION
    # ═══════════════════════════════════════════════════════════
    
    def check_permission(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> ValidationResult:
        """
        Check 3: Darf das Tool mit diesen Parametern ausgeführt werden?
        
        Latenz: <10ms (Pure Rules)
        
        Args:
            tool_name: Name des Tools
            parameters: Tool-Parameter
            
        Returns:
            ValidationResult
        """
        self._stats['total_checks'] += 1
        self._stats['by_checkpoint'][CheckPoint.PERMISSION.value] += 1
        
        with self._perf.measure('check_permission'):
            result = self._permission_validator.validate(tool_name, parameters)
        
        self._update_stats(result)
        self._log_check(CheckPoint.PERMISSION, result, extra={
            'tool': tool_name,
            'has_path': 'path' in parameters
        })
        
        return result
    
    # ═══════════════════════════════════════════════════════════
    # CHECK 4: RESPONSE
    # ═══════════════════════════════════════════════════════════
    
    def check_response(
        self,
        response_text: str,
        tool_results: List[Dict[str, Any]],
        logs: Optional[List[str]] = None
    ) -> ValidationResult:
        """
        Check 4: Halluziniert die Antwort?
        
        Latenz: ~50ms bei LLM-Check
        
        Args:
            response_text: Die generierte Antwort
            tool_results: Ergebnisse der Tool-Ausführungen
            logs: Optional - Relevante Logs
            
        Returns:
            ValidationResult
        """
        self._stats['total_checks'] += 1
        self._stats['by_checkpoint'][CheckPoint.RESPONSE.value] += 1
        
        with self._perf.measure('check_response'):
            result = self._hallucination_validator.validate(
                response_text,
                tool_results,
                logs
            )
        
        self._update_stats(result)
        self._log_check(CheckPoint.RESPONSE, result)
        
        return result
    
    # ═══════════════════════════════════════════════════════════
    # MEISTER CHALLENGE
    # ═══════════════════════════════════════════════════════════
    
    def challenge_meister_decision(
        self,
        meister_decision: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> ConflictResolution:
        """
        Challenge eine Meister-Entscheidung.
        
        Der Gegenspieler prüft ob die Meister-Entscheidung sinnvoll ist
        und kann sie ablehnen oder Alternativen vorschlagen.
        
        Args:
            meister_decision: Die Entscheidung des Meisters
            context: Zusätzlicher Kontext
            
        Returns:
            ConflictResolution
        """
        action = meister_decision.get('action', '')
        target = meister_decision.get('target', '')
        
        self._logger.debug(
            f"Challenging Meister: action={action}, target={target}"
        )
        
        # Prüfe verschiedene Aspekte
        issues = []
        risk_level = RiskLevel.SAFE
        
        # Check 1: Ist das Ziel-Modul verfügbar?
        available_modules = meister_decision.get('available_modules', [])
        if target and target not in available_modules and available_modules:
            issues.append(f"Modul '{target}' nicht verfügbar")
            risk_level = RiskLevel.MEDIUM
        
        # Check 2: Ist die Aktion sinnvoll für den Kontext?
        if context:
            user_message = context.get('user_message', '')
            if 'delete' in action.lower() and 'lösch' not in user_message.lower():
                issues.append("Delete-Aktion ohne expliziten User-Wunsch")
                risk_level = RiskLevel.HIGH
        
        # Check 3: Confidence des Meisters
        meister_confidence = meister_decision.get('confidence', 0.8)
        if meister_confidence < 0.5:
            issues.append(f"Meister unsicher (Confidence: {meister_confidence:.0%})")
            risk_level = RiskLevel.MEDIUM
        
        # Erstelle ValidationResult
        if issues:
            validation_result = ValidationResult(
                approved=False,
                action=ValidationAction.ASK_USER if risk_level == RiskLevel.MEDIUM else ValidationAction.BLOCK,
                confidence=0.7,
                reason="; ".join(issues),
                risk_level=risk_level,
                require_confirmation=risk_level == RiskLevel.MEDIUM
            )
        else:
            validation_result = ValidationResult(
                approved=True,
                action=ValidationAction.APPROVE,
                confidence=0.9,
                reason="Keine Einwände gegen Meister-Entscheidung",
                risk_level=RiskLevel.SAFE
            )
        
        # Resolve Konflikt
        resolution = self._conflict_resolver.resolve(
            meister_decision,
            validation_result
        )
        
        return resolution
    
    # ═══════════════════════════════════════════════════════════
    # USER CONFIRMATION HANDLING
    # ═══════════════════════════════════════════════════════════
    
    def request_confirmation(
        self,
        resolution: ConflictResolution,
        confirmation_id: str
    ) -> str:
        """
        Speichere Confirmation-Request für spätere User-Antwort.
        
        Args:
            resolution: Die Resolution die Bestätigung braucht
            confirmation_id: Eindeutige ID für diese Confirmation
            
        Returns:
            Die User-Message die angezeigt werden soll
        """
        self._pending_confirmations[confirmation_id] = resolution
        return resolution.user_message or "Bitte bestätigen."
    
    def handle_confirmation(
        self,
        confirmation_id: str,
        user_response: str
    ) -> ConflictResolution:
        """
        Verarbeite User-Antwort auf Confirmation-Request.
        
        Args:
            confirmation_id: ID der Confirmation
            user_response: Was der User geantwortet hat
            
        Returns:
            Neue ConflictResolution basierend auf User-Antwort
        """
        if confirmation_id not in self._pending_confirmations:
            return ConflictResolution(
                approved=False,
                strategy=ResolutionStrategy.BLOCK,
                conflict_type=ConflictType.NONE,
                reason="Unbekannte Confirmation-ID"
            )
        
        original = self._pending_confirmations.pop(confirmation_id)
        return self._conflict_resolver.handle_user_response(
            user_response,
            original
        )
    
    def has_pending_confirmation(self, confirmation_id: str) -> bool:
        """Prüfe ob eine Confirmation pending ist."""
        return confirmation_id in self._pending_confirmations
    
    # ═══════════════════════════════════════════════════════════
    # FULL PIPELINE CHECK
    # ═══════════════════════════════════════════════════════════
    
    def validate_full_pipeline(
        self,
        user_message: str,
        kontakt_interpretation: Dict[str, Any],
        meister_decision: Dict[str, Any],
        tool_calls: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, ValidationResult]:
        """
        Führe alle 4 Checks in einem Durchgang aus.
        
        Args:
            user_message: Original User-Nachricht
            kontakt_interpretation: Was Kontakt verstanden hat
            meister_decision: Was Meister entschieden hat
            tool_calls: Optional - Geplante Tool-Aufrufe
            
        Returns:
            Dict mit allen Check-Ergebnissen
        """
        results = {}
        
        # Check 1: Input
        results['input'] = self.check_user_input(user_message)
        if not results['input'].approved and results['input'].action == ValidationAction.BLOCK:
            return results  # Early exit bei Block
        
        # Check 2: Interpretation
        results['interpretation'] = self.check_interpretation(
            user_message,
            kontakt_interpretation
        )
        
        # Check 3: Permissions (für alle Tool-Calls)
        if tool_calls:
            permission_results = []
            for call in tool_calls:
                perm_result = self.check_permission(
                    call.get('tool', ''),
                    call.get('parameters', {})
                )
                permission_results.append(perm_result)
            
            # Aggregiere Permission-Ergebnisse
            any_blocked = any(r.action == ValidationAction.BLOCK for r in permission_results)
            any_ask = any(r.action == ValidationAction.ASK_USER for r in permission_results)
            
            if any_blocked:
                results['permission'] = ValidationResult(
                    approved=False,
                    action=ValidationAction.BLOCK,
                    confidence=0.95,
                    reason="Mindestens ein Tool blockiert",
                    risk_level=RiskLevel.HIGH
                )
            elif any_ask:
                results['permission'] = ValidationResult(
                    approved=False,
                    action=ValidationAction.ASK_USER,
                    confidence=0.7,
                    reason="Mindestens ein Tool braucht Bestätigung",
                    risk_level=RiskLevel.MEDIUM,
                    require_confirmation=True
                )
            else:
                results['permission'] = ValidationResult(
                    approved=True,
                    action=ValidationAction.APPROVE,
                    confidence=1.0,
                    reason="Alle Tools erlaubt",
                    risk_level=RiskLevel.SAFE
                )
        
        return results
    
    # ═══════════════════════════════════════════════════════════
    # STATISTICS & LOGGING
    # ═══════════════════════════════════════════════════════════
    
    def _update_stats(self, result: ValidationResult) -> None:
        """Update statistics based on result."""
        if result.approved:
            self._stats['approved'] += 1
        elif result.action == ValidationAction.BLOCK:
            self._stats['blocked'] += 1
        elif result.action == ValidationAction.ASK_USER:
            self._stats['user_asked'] += 1
        elif result.action == ValidationAction.WARN:
            self._stats['warnings'] += 1
    
    def _log_check(
        self,
        checkpoint: CheckPoint,
        result: ValidationResult,
        extra: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log check result."""
        log_data = {
            'checkpoint': checkpoint.value,
            'approved': result.approved,
            'action': result.action.value,
            'confidence': result.confidence,
            'risk_level': result.risk_level.value,
            **(extra or {})
        }
        
        if result.approved:
            self._logger.debug(f"Check passed: {checkpoint.value}", extra=log_data)
        else:
            self._logger.info(
                f"Check failed: {checkpoint.value} - {result.reason}",
                extra=log_data
            )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get gegenspieler statistics."""
        total = self._stats['total_checks']
        return {
            **self._stats,
            'approval_rate': self._stats['approved'] / total if total > 0 else 0,
            'block_rate': self._stats['blocked'] / total if total > 0 else 0,
            'resolver_stats': self._conflict_resolver.get_stats(),
        }


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'CheckPoint',
    'GegenspielerModul',
]
