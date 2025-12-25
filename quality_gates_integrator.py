"""
Quality Gates Integration für Feature Builder V3
Automatische Code-Validierung und Auto-Fix nach Generierung
"""
from pathlib import Path
from typing import Dict, Any, List
import sys

# Add builders to path
sys.path.insert(0, str(Path(__file__).parent))

from builders.quality_gates import (
    QualityGatesCoordinator,
    GateConfig,
    PostGenerationGate,
    PreIntegrationGate
)


class QualityGatesIntegrator:
    """
    Integriert Quality Gates in Feature Builder V3
    Validiert und fixt generierten Code automatisch
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialisiert den Integrator
        
        Args:
            config_path: Pfad zu Quality Gates Config (optional)
        """
        print("\n[Quality Gates] Initialisiere...")
        
        # Lade Config
        self.config = GateConfig(config_path)
        
        # Erstelle Coordinator mit Post-Generation und Pre-Integration Gates
        self.coordinator = QualityGatesCoordinator(config=self.config)
        
        print(f"[Quality Gates] {len(self.coordinator.gates)} Gates aktiv")
        print(f"                - PostGenerationGate")
        print(f"                - PreIntegrationGate")
        print(f"                - Auto-Fix: {self.config.is_auto_fix_enabled()}")
        
        self.validation_results = []
    
    def validate_generated_code(
        self,
        code_dict: Dict[str, str],
        apply_fixes: bool = True,
        max_iterations: int = 3
    ) -> Dict[str, Any]:
        """
        Validiert generierten Code (nur Python-Dateien)
        
        Args:
            code_dict: Dictionary mit {filename: code_content}
            apply_fixes: Ob Auto-Fixes angewendet werden sollen
            max_iterations: Maximale Fix-Iterationen
            
        Returns:
            Dictionary mit Validierungsergebnissen
        """
        print(f"\n{'='*70}")
        print("[Quality Gates] Validiere generierten Code (nur .py Dateien)")
        print(f"{'='*70}")
        
        all_results = []
        total_issues = 0
        total_fixes = 0
        files_with_issues = []
        
        for filename, code in code_dict.items():
            # Nur Python-Dateien validieren
            if not filename.endswith('.py'):
                print(f"\n[Skip] {filename} (nicht .py)")
                continue
                
            print(f"\n[Validate] {filename}")
            
            # Prepare target
            target = {
                "content": code,
                "file_path": filename
            }
            
            # Run Quality Gates
            result = self.coordinator.execute_gates(
                target=target,
                apply_fixes=apply_fixes,
                max_iterations=max_iterations
            )
            
            # Update code if fixes were applied
            if apply_fixes and result['total_fixes'] > 0:
                code_dict[filename] = target['content']
                print(f"           ✅ {result['total_fixes']} Fixes angewendet")
            
            # Track results
            all_results.append({
                'filename': filename,
                'result': result
            })
            
            total_issues += result['total_issues']
            total_fixes += result['total_fixes']
            
            if result['overall_status'] != 'PASSED':
                files_with_issues.append(filename)
            
            # Show status
            status_icon = "✅" if result['overall_status'] == 'PASSED' else "⚠️"
            print(f"           {status_icon} Status: {result['overall_status']}")
            print(f"           Issues: {result['total_issues']}")
        
        # Summary
        print(f"\n{'='*70}")
        print("[Quality Gates] ZUSAMMENFASSUNG")
        print(f"{'='*70}")
        print(f"Dateien geprüft:     {len(code_dict)}")
        print(f"Dateien mit Issues:  {len(files_with_issues)}")
        print(f"Gesamt Issues:       {total_issues}")
        print(f"Gesamt Fixes:        {total_fixes}")
        
        if len(files_with_issues) == 0:
            print(f"\n✅ ALLE DATEIEN BESTANDEN!")
        else:
            print(f"\n⚠️  Dateien mit verbleibenden Issues:")
            for fname in files_with_issues:
                print(f"   - {fname}")
        
        return {
            'total_files': len(code_dict),
            'files_with_issues': len(files_with_issues),
            'total_issues': total_issues,
            'total_fixes': total_fixes,
            'all_passed': len(files_with_issues) == 0,
            'detailed_results': all_results
        }
    
    def validate_single_file(
        self,
        filename: str,
        code: str,
        apply_fixes: bool = True
    ) -> Dict[str, Any]:
        """
        Validiert eine einzelne Datei
        
        Args:
            filename: Dateiname
            code: Code-Content
            apply_fixes: Ob Auto-Fixes angewendet werden sollen
            
        Returns:
            Validierungsergebnis + gefixter Code
        """
        target = {
            "content": code,
            "file_path": filename
        }
        
        result = self.coordinator.execute_gates(
            target=target,
            apply_fixes=apply_fixes,
            max_iterations=3
        )
        
        return {
            'result': result,
            'fixed_code': target['content'],
            'fixes_applied': result['total_fixes']
        }
    
    def get_quality_report(self) -> Dict[str, Any]:
        """
        Gibt Quality Report zurück
        
        Returns:
            Dictionary mit Quality Metrics
        """
        return self.coordinator.get_report()


# Convenience Functions für direkten Import

def validate_feature_code(
    code_dict: Dict[str, str],
    apply_fixes: bool = True
) -> Dict[str, Any]:
    """
    Convenience Function: Validiert Feature Code
    
    Args:
        code_dict: {filename: code} Dictionary
        apply_fixes: Auto-Fix aktivieren
        
    Returns:
        Validierungsergebnisse
    """
    integrator = QualityGatesIntegrator()
    return integrator.validate_generated_code(code_dict, apply_fixes)


def quick_validate(code: str, filename: str = "temp.py") -> bool:
    """
    Convenience Function: Schnelle Validierung
    
    Args:
        code: Python Code
        filename: Dateiname (optional)
        
    Returns:
        True wenn valide, False sonst
    """
    integrator = QualityGatesIntegrator()
    result = integrator.validate_single_file(filename, code, apply_fixes=False)
    return result['result']['overall_status'] == 'PASSED'
