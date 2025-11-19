"""
Feature Builder V3 - FIXED CODE FILE PARSING (Windows Compatible)
"""
import os
import time
import json
import re
from pathlib import Path
from typing import List, Dict, Optional
from anthropic import Anthropic
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class FeatureBuilderV3:
    """Feature Builder mit VERBESSERTEM Code Parsing"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("[ERROR] ANTHROPIC_API_KEY fehlt")
        
        self.client = Anthropic(api_key=self.api_key)
        self.haiku = "claude-3-5-haiku-20241022"
        self.sonnet = "claude-sonnet-4-5-20250929"
        
        self.total_cost = 0.0
        self.calls = []
        
        print("[OK] Feature Builder V3 (FIXED Parsing)")
        print("     Haiku 4.5 / Sonnet 4.5\n")
    
    def build_feature(self, feature_name: str, description: str,
                     complexity: str = "medium") -> Dict:
        """Baut Feature"""
        print(f"\n{'='*60}")
        print(f"[BUILD] {feature_name} ({complexity})")
        print(f"{'='*60}\n")
        
        model = self.sonnet if complexity in ["medium", "high"] else self.haiku
        print(f"[MODEL] {model}\n")
        
        # Phase 1: Architektur
        print("[Phase 1] Architektur...")
        architecture = self._call_claude(
            prompt=f"""Plane Architektur für {feature_name}:

{description}

Format: Komponenten, Dateien, Dependencies""",
            model=self.haiku,
            max_tokens=4096
        )
        
        # Phase 2: Code (MIT STREAMING + VERBESSERTER PROMPT!)
        code_max_tokens = 8000 if "haiku" in model else 32000
        print(f"\n[Phase 2] Code (Streaming, max {code_max_tokens} tokens)...")
        
        # VERBESSERTER PROMPT mit klaren Format-Instruktionen
        code_prompt = f"""Generiere VOLLSTÄNDIGEN Python-Code für {feature_name}:

{description}

Architektur: {architecture}

CRITICAL FORMAT REQUIREMENTS:
1. For EACH file, use EXACTLY this format:
   
   FILENAME: path/to/file.py
   ```python
   [complete code here]
   ```

2. Example:
   FILENAME: memory/user_manager.py
   ```python
   class UserManager:
       pass
   ```
   
   FILENAME: tests/test_user.py
   ```python
   def test_user():
       pass
   ```

3. Include complete implementation (not stubs!)
4. Use type hints
5. Include docstrings
6. Add error handling

Generate ALL files now:"""
        
        code_response = self._call_claude_streaming(
            prompt=code_prompt,
            model=model,
            max_tokens=code_max_tokens
        )
        
        # VERBESSERTER Parser
        code = self._parse_code_files_v3(code_response)
        
        if not code:
            print("[WARNING] No code files parsed! Using fallback parser...")
            code = self._parse_code_files_fallback(code_response)
        
        print(f"     [PARSED] {len(code)} file(s)")
        
        # Phase 3: Tests
        print("\n[Phase 3] Tests...")
        tests = self._call_claude(
            prompt=f"""Schreibe pytest-Tests für {feature_name}.

Files: {', '.join(code.keys())}

Format: Vollständige test_*.py Datei""",
            model=self.haiku,
            max_tokens=8000
        )
        
        # Phase 4: Docs
        print("\n[Phase 4] Doku...")
        docs = self._call_claude(
            prompt=f"""README.md für {feature_name}.

Dateien: {', '.join(code.keys())}

Format: Übersicht, Installation, Usage, API""",
            model=self.haiku,
            max_tokens=4000
        )
        
        result = {
            'feature_name': feature_name,
            'architecture': architecture,
            'code': code,
            'tests': tests,
            'docs': docs,
            'total_cost': self.total_cost,
            'calls': len(self.calls)
        }
        
        print(f"\n{'='*60}")
        print(f"[DONE] Calls: {len(self.calls)} | ${self.total_cost:.4f}")
        print(f"{'='*60}\n")
        
        return result
    
    def _call_claude(self, prompt: str, model: str, max_tokens: int) -> str:
        """Normaler API Call"""
        response = self.client.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}]
        )
        
        self._track_cost(response.usage, model, False)
        return response.content[0].text
    
    def _call_claude_streaming(self, prompt: str, model: str, max_tokens: int) -> str:
        """Streaming API Call"""
        response_text = ""
        
        with self.client.messages.stream(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}]
        ) as stream:
            for text in stream.text_stream:
                response_text += text
            
            final_message = stream.get_final_message()
            self._track_cost(final_message.usage, model, True)
        
        return response_text
    
    def _track_cost(self, usage, model: str, streaming: bool):
        """Cost Tracking"""
        input_tokens = usage.input_tokens
        output_tokens = usage.output_tokens
        
        if "haiku" in model:
            cost = (input_tokens * 1.0 + output_tokens * 5.0) / 1_000_000
        else:
            cost = (input_tokens * 3.0 + output_tokens * 15.0) / 1_000_000
        
        self.total_cost += cost
        self.calls.append({
            'model': model,
            'input_tokens': input_tokens,
            'output_tokens': output_tokens,
            'cost': cost,
            'streaming': streaming
        })
        
        mode = "[STREAMING]" if streaming else ""
        print(f"     [OK] {input_tokens:,} in / {output_tokens:,} out / ${cost:.4f} {mode}")
    
    def _parse_code_files_v3(self, response: str) -> Dict[str, str]:
        """IMPROVED: Parse FILENAME: + code blocks"""
        files = {}
        
        # Pattern: FILENAME: path followed by ```python code ```
        pattern = r'FILENAME:\s*([^\n]+)\s*```(?:python)?\s*(.*?)```'
        
        matches = re.finditer(pattern, response, re.DOTALL)
        
        for match in matches:
            filepath = match.group(1).strip()
            code = match.group(2).strip()
            files[filepath] = code
        
        return files
    
    def _parse_code_files_fallback(self, response: str) -> Dict[str, str]:
        """Fallback: Parse old FILE: format"""
        files = {}
        current_file = None
        current_code = []
        
        for line in response.split('\n'):
            if line.startswith('FILE: ') or line.startswith('FILENAME: '):
                if current_file:
                    files[current_file] = '\n'.join(current_code)
                current_file = line.split(':', 1)[1].strip()
                current_code = []
            elif line.startswith('```'):
                continue
            elif current_file:
                current_code.append(line)
        
        if current_file:
            files[current_file] = '\n'.join(current_code)
        
        return files
    
    def save_results(self, result: Dict, output_dir: str = "features"):
        """Speichert Ergebnisse"""
        output_path = Path(output_dir) / result['feature_name']
        output_path.mkdir(parents=True, exist_ok=True)
        
        print(f"\n[SAVE] Speichere in: {output_path}\n")
        
        # Code Files
        if 'code' in result and result['code']:
            for file_path, content in result['code'].items():
                full_path = output_path / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_text(content, encoding='utf-8')
                print(f"[OK] Saved: {full_path}")
        else:
            print("[WARNING] No code files to save!")
        
        # Tests
        if 'tests' in result:
            test_path = output_path / f"test_{result['feature_name']}.py"
            test_path.write_text(result['tests'], encoding='utf-8')
            print(f"[OK] Saved: {test_path}")
        
        # Docs
        if 'docs' in result:
            doc_path = output_path / "README.md"
            doc_path.write_text(result['docs'], encoding='utf-8')
            print(f"[OK] Saved: {doc_path}")
        
        # Meta
        meta_path = output_path / "META.json"
        meta_path.write_text(json.dumps({
            'feature_name': result['feature_name'],
            'total_cost': result['total_cost'],
            'calls': result['calls'],
            'files_generated': len(result.get('code', {})),
            'timestamp': datetime.now().isoformat()
        }, indent=2), encoding='utf-8')
        print(f"[OK] Saved: {meta_path}")
        
        return str(output_path)
    
    def get_stats(self):
        """Stats"""
        print(f"\n{'='*60}")
        print(f"[STATS] {len(self.calls)} calls | ${self.total_cost:.4f}")
        
        if self.calls:
            streaming = [c for c in self.calls if c.get('streaming')]
            print(f"        Streaming calls: {len(streaming)}")
            
            total_in = sum(c['input_tokens'] for c in self.calls)
            total_out = sum(c['output_tokens'] for c in self.calls)
            print(f"        Tokens: {total_in:,} in / {total_out:,} out")
        
        print(f"{'='*60}\n")


if __name__ == "__main__":
    # Test mit einem kleinen Feature
    builder = FeatureBuilderV3()
    
    result = builder.build_feature(
        feature_name="test_calculator",
        description="Create a simple calculator class with add/subtract/multiply/divide methods",
        complexity="low"
    )
    
    output_dir = builder.save_results(result)
    builder.get_stats()
    
    print(f"\n[DONE] Generated {len(result['code'])} files in {output_dir}")
    for filepath in result['code'].keys():
        print(f"       - {filepath}")
