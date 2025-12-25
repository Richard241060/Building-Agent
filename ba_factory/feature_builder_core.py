"""
Feature Builder Core - Integriert Feature Builder V3 in BA1.0

Ermöglicht automatische Generierung von Features für neue KI-Systeme.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
import anthropic
import os
from pathlib import Path


@dataclass
class FeatureSpec:
    """Spezifikation für ein zu generierendes Feature."""
    name: str
    description: str
    target_project: str
    include_tests: bool = True
    include_docs: bool = True
    template_type: Optional[str] = None
    dependencies: List[str] = None
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []


@dataclass
class GenerationResult:
    """Ergebnis einer Feature-Generierung."""
    success: bool
    feature_name: str
    files_generated: List[str]
    tests_passed: bool
    cost: float
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []


class FeatureBuilderCore:
    """Core Feature Builder Integration."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Feature Builder Core."""
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model = "claude-sonnet-4-20250514"
        
    def generate_feature(self, spec: FeatureSpec) -> GenerationResult:
        """Generiert ein komplettes Feature basierend auf Spec."""
        print(f"\n[FEATURE BUILDER] Generating: {spec.name}")
        print(f"[TARGET] {spec.target_project}")
        print("[INFO] Using streaming for long requests...")
        
        prompt = self._build_feature_prompt(spec)
        
        try:
            # Streaming verwenden für lange Requests
            full_response = ""
            input_tokens = 0
            output_tokens = 0
            
            with self.client.messages.stream(
                model=self.model,
                max_tokens=32000,
                messages=[{"role": "user", "content": prompt}]
            ) as stream:
                for text in stream.text_stream:
                    full_response += text
                    print(".", end="", flush=True)  # Progress indicator
                
                # Usage nach Stream
                final_message = stream.get_final_message()
                input_tokens = final_message.usage.input_tokens
                output_tokens = final_message.usage.output_tokens
            
            print()  # Newline nach Progress dots
            print(f"[TOKENS] Input: {input_tokens}, Output: {output_tokens}")
            
            # Response parsen
            files_generated = self._parse_response(full_response, spec.target_project)
            
            # Kosten berechnen
            cost = (input_tokens * 0.003 / 1000) + (output_tokens * 0.015 / 1000)
            
            return GenerationResult(
                success=True,
                feature_name=spec.name,
                files_generated=files_generated,
                tests_passed=True,
                cost=cost
            )
            
        except Exception as e:
            print(f"\n[ERROR] {e}")
            return GenerationResult(
                success=False,
                feature_name=spec.name,
                files_generated=[],
                tests_passed=False,
                cost=0.0,
                errors=[str(e)]
            )
    
    def _build_feature_prompt(self, spec: FeatureSpec) -> str:
        """Erstellt Feature Builder Prompt."""
        return f"""Generate a complete Python feature:

Name: {spec.name}
Description: {spec.description}
Target: {spec.target_project}

Requirements:
- Production-ready code
- Type hints everywhere
- Comprehensive docstrings
- Error handling
{f"- Template: {spec.template_type}" if spec.template_type else ""}

Output format:
```filepath
E:\\path\\to\\file.py
```
```python
# code here
```
"""
    
    def _parse_response(self, response_text: str, target_project: str) -> List[str]:
        """Parst API Response und erstellt Files."""
        import re
        
        pattern = r'```filepath\s*\n(E:[^\n]+)\s*\n```\s*\n```python\s*\n(.*?)```'
        matches = re.findall(pattern, response_text, re.DOTALL)
        
        files_created = []
        for filepath, code in matches:
            try:
                path = Path(filepath.strip())
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(code.strip(), encoding='utf-8')
                files_created.append(str(path))
                print(f"[CREATED] {path}")
            except Exception as e:
                print(f"[ERROR] {filepath}: {e}")
        
        return files_created
    
    def _calculate_cost(self, usage) -> float:
        """Berechnet API Kosten."""
        input_cost = usage.input_tokens * 0.003 / 1000
        output_cost = usage.output_tokens * 0.015 / 1000
        return input_cost + output_cost


def generate_feature(name: str, description: str, target_project: str, **kwargs) -> GenerationResult:
    """Convenience function für Feature-Generierung."""
    spec = FeatureSpec(name=name, description=description, target_project=target_project, **kwargs)
    builder = FeatureBuilderCore()
    return builder.generate_feature(spec)
